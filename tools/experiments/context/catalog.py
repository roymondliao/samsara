"""T08: build index variants and summarise context-cost trials.

Standard library only. Nothing here calls a host or a model. Byte counts are
a file-layer proxy (count_source="file-bytes"); they never stand in for a
host-reported token value.
"""

import hashlib
from pathlib import Path
from shutil import copytree, ignore_patterns

UNKNOWN = None  # an unmeasured value stays None, never 0
STATUSES = {"observed", "blocked", "not_run", "invalid"}


def _digest(root):
    return {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def build_variant(skills_root, targets, out, unrelated):
    """Copy `targets` from skills_root into out/ and add `unrelated` filler skills.

    Filler skills have unique names, a one-line description and a short body
    that is unrelated to observation comparison. Returns a manifest with the
    sha256 of every file so two variants can be checked for identical targets.
    """
    skills_root, out = Path(skills_root), Path(out)
    if out.resolve().is_relative_to(skills_root.resolve()):
        raise ValueError("variant root must be outside source")
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"variant root not empty: {out}")
    for name in targets:
        if (
            Path(name).name != name
            or name in ("", ".", "..")
            or (skills_root / name).is_symlink()
        ):
            raise ValueError(name)
        copytree(
            skills_root / name,
            out / name,
            ignore=ignore_patterns("__pycache__", "*.pyc"),
        )
    for i in range(unrelated):
        name = f"filler-{i:03d}"
        (out / name).mkdir(parents=True)
        (out / name / "SKILL.md").write_text(
            f"---\nname: {name}\n"
            f"description: Format recipe card number {i} as a printable list.\n"
            f"---\n\n# {name}\n\nRewrite the given recipe {i} as bullet points.\n"
        )
    return {
        "targets": sorted(targets),
        "unrelated": unrelated,
        "files": _digest(out),
    }


def split_skill(text):
    """Return (frontmatter, body) of a SKILL.md; frontmatter is what an index shows."""
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            return text[4:end], text[end + 4 :]
    return "", text


def file_cost(variant_root):
    """Per-skill file-layer bytes: index (frontmatter) vs body (rest of the tree)."""
    root = Path(variant_root)
    costs = {}
    for skill in sorted(p for p in root.iterdir() if (p / "SKILL.md").is_file()):
        head, body = split_skill((skill / "SKILL.md").read_text())
        extra = sum(
            f.stat().st_size
            for f in skill.rglob("*")
            if f.is_file() and f.name != "SKILL.md" and "__pycache__" not in f.parts
        )
        costs[skill.name] = {
            "index_bytes": len(head.encode()),
            "body_bytes": len(body.encode()) + extra,
        }
    return {
        "count_source": "file-bytes",
        "unit": "bytes",
        "skills": costs,
        "index_total": sum(c["index_bytes"] for c in costs.values()),
    }


def is_valid(trial):
    return (
        trial.get("status") == "observed"
        and bool(trial.get("selected_tool"))
        and type(trial.get("answer_correct")) is bool
        and bool(trial.get("expected_tool"))
    )


def summarize(trials):
    """Per host and variant: correct / valid, plus invalid and unverified counts."""
    out = {}
    for t in trials:
        row = out.setdefault(t["host"], {}).setdefault(
            t["variant"],
            {
                "total": 0,
                "valid": 0,
                "correct": 0,
                "tool_correct": 0,
                "invalid": 0,
                "unverified": 0,
            },
        )
        row["total"] += 1
        if is_valid(t):
            row["valid"] += 1
            row["correct"] += t["answer_correct"] is True
            row["tool_correct"] += t["selected_tool"] == t.get("expected_tool")
        elif t.get("status") == "invalid":
            row["invalid"] += 1
        else:
            row["unverified"] += 1
    return out


def unselected_body_verdict(trial, skill_names):
    """Did the run read a body of a skill it did not select?

    pass only when body-read evidence exists and lists no unselected skill.
    Host injection that cannot be attributed is kept as a gap.
    """
    claim = f"{trial.get('request_id')}: no unselected skill body read"
    reads = trial.get("body_reads")
    gaps = []
    if trial.get("host_injection") is UNKNOWN:
        gaps.append("host injection source unknown")
    if reads is None:
        return {
            "claim": claim,
            "status": "unknown",
            "evidence": [],
            "gaps": ["no body-read evidence"] + gaps,
        }
    selected = trial.get("selected_tool")
    bad = sorted({r.split("/", 1)[0] for r in reads} & (set(skill_names) - {selected}))
    evidence = [trial.get("source")] if trial.get("source") else []
    if bad:
        return {
            "claim": claim,
            "status": "fail",
            "evidence": evidence,
            "gaps": [f"read unselected body: {n}" for n in bad] + gaps,
        }
    if not evidence:
        gaps.append("body_reads has no source")
    return {
        "claim": claim,
        "status": "unknown" if gaps else "pass",
        "evidence": evidence,
        "gaps": gaps,
    }


def index_observation(trial, trace_id):
    """Map a trial's index count to a T01 Observation plus its one-value trace.

    Returns (None, gap) when the count is unknown so callers cannot compare a
    fabricated zero. Use the last value of the single-sample trace.
    """
    value = trial.get("index_tokens")
    if (
        type(value) is not int
        or value < 0
        or trial.get("status") != "observed"
        or not trial.get("source")
    ):
        return None, f"{trial.get('request_id')}: index count unknown"
    obs = {
        "source": f"#/traces/{trace_id}",
        "snapshot": trial["snapshot"],
        "metric": "index_tokens",
        "unit": trial["unit"],
        "conditions": {
            "method": "index-count",
            "statistic": "last",
            "host": trial["host"],
            "host_version": trial["host_version"],
            "model": trial["model"],
            "tokenizer": trial["tokenizer"],
            "count_source": trial["count_source"],
            "request": trial["request"],
            "variant": trial["variant"],
            "stage": trial["stage"],
            "initial_context": trial["initial_context"],
        },
        "value": value,
    }
    return obs, {trace_id: [value]}


def selected_cost(skills_root, selected=()):
    """Measure actual file bytes for an explicit selection. No inferred reads."""
    root = Path(skills_root).resolve()
    cost = file_cost(root)
    body = {}
    for rel in selected:
        path = (root / rel).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError(rel)
        data = path.read_bytes()
        if path.name == "SKILL.md":
            _, text = split_skill(data.decode())
            data = text.encode()
        body[path.relative_to(root).as_posix()] = len(data)
    return {
        "index_bytes": cost["index_total"],
        "selected_body_bytes": body,
        "host_tokens": None,
        "tool_return_tokens": None,
        "count_source": "file-bytes",
    }
