"""Opt-in verification of trusted standalone inputs, never a JSON execution API.

TLC message IDs and Lean trust policy adapted from pstack statechart.
See references/pstack-LICENSE.md in the installed skill.
"""

import hashlib
import json
import os
import re
import selectors
import signal
import subprocess
import tempfile
import time
from pathlib import Path

TLC_SHA256 = "936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88"
LEAN_VERSION = "4.34.1"
STANDARD = {"propext", "Classical.choice", "Quot.sound"}
IDENT = r"[A-Za-z][A-Za-z0-9_]*"
LIMIT = 1 << 20
TIMEOUT = 60
VIOLATIONS = {
    2107: (12, "initial_invariant"),
    2108: (13, "initial_property"),
    2110: (12, "invariant"),
    2112: (13, "action_property"),
    2114: (11, "deadlock"),
    2116: (13, "temporal_property"),
}


class Blocked(Exception):
    pass


def tool(variable):
    path = Path(os.environ.get(variable, ""))
    if not path.is_absolute() or not path.exists():
        raise Blocked(f"missing_{variable}")
    return path.resolve()


def source(raw, suffix):
    path = Path(raw)
    if not path.is_absolute() or path.suffix != suffix or not path.is_file():
        raise ValueError("invalid_source")
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("source_too_large")
    return path.resolve(), data


def execute(args, cwd, **env):
    """Bound both elapsed time and combined output, including descendant pipes."""
    clean = {
        "HOME": str(cwd),
        "TMPDIR": str(cwd),
        "PATH": "/usr/bin:/bin",
        "LC_ALL": "C.UTF-8",
    }
    deadline = time.monotonic() + TIMEOUT
    with (
        subprocess.Popen(
            args,
            cwd=cwd,
            env=clean | env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        ) as child,
        selectors.DefaultSelector() as ready,
    ):
        assert child.stdout is not None
        ready.register(child.stdout, selectors.EVENT_READ)
        output = bytearray()
        try:
            while True:
                left = deadline - time.monotonic()
                if left <= 0 or not ready.select(left):
                    raise Blocked("timeout")
                chunk = os.read(child.stdout.fileno(), 65536)
                if not chunk:
                    break
                output.extend(chunk)
                if len(output) > LIMIT:
                    raise Blocked("output_limit")
            code = child.wait(timeout=max(0, deadline - time.monotonic()))
            return code, output.decode("utf-8").replace(str(cwd), "<scratch>")
        except subprocess.TimeoutExpired:
            raise Blocked("timeout") from None
        finally:
            if child.returncode is None:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass


def checks(config, expected):
    """Accept simple explicit configurations, never silently narrow the claim."""
    rules = {}
    section = None
    behavior = set()
    for line in config.decode().splitlines():
        line = line.partition("\\*")[0].strip()
        if not line:
            continue
        words = line.split()
        if words[0] in ("INVARIANT", "INVARIANTS", "PROPERTY", "PROPERTIES"):
            section = "invariant" if words[0].startswith("INV") else "property"
            words = words[1:]
        elif re.fullmatch(rf"(INIT|NEXT|SPECIFICATION)\s+{IDENT}", line):
            if words[0] in behavior:
                raise ValueError("duplicate_behavior")
            behavior.add(words[0])
            section = None
            continue
        elif re.fullmatch(
            rf"CONSTANTS?\s+{IDENT}\s*=\s*(?:\d+|TRUE|FALSE|{IDENT})", line
        ):
            section = None
            continue
        elif not section:
            raise ValueError("unsupported_config")
        for name in words:
            if not re.fullmatch(IDENT, name) or name in rules:
                raise ValueError("invalid_rule")
            rules[name] = section
    if behavior not in ({"INIT", "NEXT"}, {"SPECIFICATION"}):
        raise ValueError("missing_or_mixed_behavior")
    if not rules or sorted(rules) != sorted(expected):
        raise ValueError("rule_mismatch")
    return rules


def tlc_result(code, log):
    messages = []
    opened = None
    for line in log.splitlines():
        if line.startswith("@!@!@STARTMSG"):
            start = re.fullmatch(r"@!@!@STARTMSG (\d+):(\d+) @!@!@", line)
            if opened or not start:
                return {"status": "unknown", "reason": "malformed_messages"}
            opened = int(start[1]), int(start[2]), []
        elif line.startswith("@!@!@ENDMSG"):
            if not opened or line != f"@!@!@ENDMSG {opened[0]} @!@!@":
                return {"status": "unknown", "reason": "malformed_messages"}
            messages.append((opened[0], opened[1], "\n".join(opened[2]).strip()))
            opened = None
        elif opened:
            opened[2].append(line)
    if opened or not messages or messages[-1][0] != 2186:
        return {"status": "unknown", "reason": "incomplete_run"}
    for tag, _, body in messages:
        if tag in VIOLATIONS and code == VIOLATIONS[tag][0] and body:
            trace = [msg for key, _, msg in messages if key in (2217, 2218, 2122)]
            return {
                "status": "fail",
                "violation": VIOLATIONS[tag][1],
                "finding": body,
                "trace": trace,
            }
    stats = [msg for tag, _, msg in messages if tag == 2199]
    count = (
        re.search(r"(\d+) distinct states found, 0 states left on queue", stats[0])
        if len(stats) == 1
        else None
    )
    if (
        code == 0
        and count
        and int(count[1]) > 0
        and any(
            tag == 2193 and "No error has been found" in msg for tag, _, msg in messages
        )
        and not any(level in (1, 2, 3) for _, level, _ in messages)
    ):
        return {"status": "pass", "distinct_states": int(count[1])}
    return {
        "status": "unknown",
        "reason": "no_complete_nonempty_check",
        "diagnostic": log[-1200:],
    }


def tla(args, cwd):
    if len(args) < 3:
        raise ValueError("expected_spec_config_and_rules")
    spec_path, spec = source(args[0], ".tla")
    _, cfg = source(args[1], ".cfg")
    if not re.fullmatch(IDENT, spec_path.stem):
        raise ValueError("invalid_module")
    rules = checks(cfg, args[2:])
    jar = tool("SAMSARA_TLC_JAR")
    if not jar.is_file() or hashlib.sha256(jar.read_bytes()).hexdigest() != TLC_SHA256:
        raise Blocked("tlc_version")
    java = tool("SAMSARA_JAVA")
    (cwd / spec_path.name).write_bytes(spec)
    (cwd / "Model.cfg").write_bytes(cfg)
    code, log = execute(
        [
            java,
            "-XX:+UseParallelGC",
            "-Xmx512m",
            f"-Djava.io.tmpdir={cwd}",
            "-cp",
            jar,
            "tlc2.TLC",
            "-tool",
            "-workers",
            "1",
            "-fp",
            "0",
            "-lncheck",
            "final",
            "-config",
            "Model.cfg",
            spec_path.stem,
        ],
        cwd,
    )
    return {
        "engine": "TLC 2.19 (TLA+ tools 1.7.4)",
        "jar_sha256": TLC_SHA256,
        "module": spec_path.stem,
        "rules": rules,
        "spec_sha256": hashlib.sha256(spec).hexdigest(),
        "config_sha256": hashlib.sha256(cfg).hexdigest(),
        "exit": code,
        **tlc_result(code, log),
    }


def lean(args, cwd):
    if len(args) != 2 or not all(
        part.rstrip("'").isidentifier() for part in args[1].split(".")
    ):
        raise ValueError("expected_file_and_full_theorem")
    path, data = source(args[0], ".lean")
    pin = next(
        (
            p / "lean-toolchain"
            for p in path.parents
            if (p / "lean-toolchain").is_file()
        ),
        None,
    )
    if pin and pin.read_text().strip() not in (
        f"v{LEAN_VERSION}",
        f"leanprover/lean4:v{LEAN_VERSION}",
    ):
        raise Blocked("lean_pin")
    root = tool("SAMSARA_LEAN_ROOT")
    binary = root / "bin/lean"
    audit = Path(__file__).with_name("Audit.lean")
    if (
        not audit.is_file()
        or audit.is_symlink()
        or not (root / "lib/lean/Lean.olean").is_file()
    ):
        raise Blocked("lean_resources")
    env = dict(LEAN_PATH=str(cwd), PATH=f"{root}/bin:/usr/bin:/bin")
    code, version = execute([binary, "--version"], cwd, **env)
    if code != 0 or not version.startswith(f"Lean (version {LEAN_VERSION},"):
        raise Blocked("lean_version")
    target = args[1]
    facts = {
        "engine": version.strip(),
        "theorem": target,
        "source_sha256": hashlib.sha256(data).hexdigest(),
    }
    (cwd / "Subject.lean").write_bytes(data)
    code, log = execute([binary, "-o", "Subject.olean", "Subject.lean"], cwd, **env)
    if code != 0 or not (cwd / "Subject.olean").is_file():
        return dict(
            facts, status="unknown", reason="compile_error", diagnostic=log[-1200:]
        )
    code, log = execute([binary, "--run", audit, target], cwd, **env)
    if code != 0:
        return dict(
            facts, status="unknown", reason="audit_error", diagnostic=log[-1200:]
        )
    result = json.loads(log)
    if (
        not isinstance(result, dict)
        or result.keys() != {"theorem", "statement", "axioms"}
        or result["theorem"] != target
        or not isinstance(result["statement"], str)
        or not result["statement"].strip()
        or not isinstance(result["axioms"], list)
        or not all(isinstance(a, str) and a for a in result["axioms"])
    ):
        raise Blocked("audit_mismatch")
    rejected = sorted(set(result["axioms"]) - STANDARD)
    return dict(
        facts, **result, status="fail" if rejected else "pass", rejected_axioms=rejected
    )


def verify(op, args):
    try:
        with tempfile.TemporaryDirectory(prefix="samsara-formal-") as scratch:
            result = (tla if op == "tla-check" else lean)(args, Path(scratch))
        return 0, {"status": "ok", "result": result}
    except Blocked as error:
        return 3, {"status": "blocked", "reason": str(error)}
    except (UnicodeError, json.JSONDecodeError):
        return 3, {"status": "blocked", "reason": "invalid_encoding_or_output"}
    except ValueError as error:
        return 2, {"status": "invalid", "reason": str(error)}
