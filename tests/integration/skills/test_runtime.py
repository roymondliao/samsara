"""Execute installed tools as a consumer, with no imports from the checkout."""

import json
import os
import platform
import re
import runpy
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from tools.verification.release import manifest, stage

MANAGED = Path.home() / ".local/share/uv/python"
ROOT = Path(__file__).resolve().parents[3]
COMPARE = "compare-observations"
CHECK = "check-evidence"
SNAPSHOT = {"head": "rev", "diff": "clean"}


@pytest.fixture
def installed(tmp_path, monkeypatch):
    release = tmp_path / "installed copy"
    stage(ROOT / "skills", "local", {}, release)
    root = release / "release/samsara"
    project, home = tmp_path / "project", tmp_path / "home"
    home.mkdir()
    project.mkdir()
    monkeypatch.chdir(project)
    monkeypatch.setenv("HOME", str(home))
    return root


def uv_home(monkeypatch):
    uv = shutil.which("uv")
    assert uv
    home = Path.home()
    bin_dir = home / ".local/bin"
    bin_dir.mkdir(parents=True)
    (bin_dir / "uv").symlink_to(uv)
    monkeypatch.setenv("PATH", str(bin_dir))
    return home / ".local/share/uv/python"


def expose_python(destination, prefix, version):
    (destination / "bin").mkdir(parents=True)
    shutil.copy2(prefix / f"bin/python{version}", destination / f"bin/python{version}")
    (destination / "lib").symlink_to(prefix / "lib")


@pytest.fixture
def runtime(installed, monkeypatch):
    # CI can provide CPython outside the standard system search directories.
    if not any(
        (Path(folder) / "python3.14").is_file()
        for folder in ("/usr/bin", "/usr/local/bin", "/opt/homebrew/bin")
    ):
        system = "macos" if sys.platform == "darwin" else "linux"
        arch = platform.machine().replace("arm64", "aarch64")
        abi = "none" if system == "macos" else "gnu"
        name = f"cpython-{platform.python_version()}-{system}-{arch}-{abi}"
        expose_python(uv_home(monkeypatch) / name, Path(sys.base_prefix), "3.14")
    return installed


def input_validator(root, op):
    path = root / "tools" / op / "input.schema.json"
    schema = json.loads(path.read_text())
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    Draft202012Validator.check_schema(schema)
    pending = [schema]
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            for key in ("$ref", "$dynamicRef"):
                if key in node:
                    assert node[key].startswith("#/$defs/"), (op, node[key])
            pending.extend(node.values())
        elif isinstance(node, list):
            pending.extend(node)
    return Draft202012Validator(schema)


def invoke(root, op, data=b"", *, probe=False, code=0):
    cmd = ["/bin/sh", str(root / "scripts/run.sh")]
    if probe:
        cmd.append("--probe")
    cmd.append(op)
    raw = (
        data
        if isinstance(data, bytes)
        else json.dumps({"v": 1, "input": data}).encode()
    )
    run = subprocess.run(cmd, input=raw, capture_output=True, timeout=15)
    assert run.returncode == code, (run.stdout, run.stderr)
    assert not run.stderr
    assert len(run.stdout.splitlines()) == 1
    output = json.loads(run.stdout)
    assert output["v"] == 1
    assert output["op"] == ("" if output.get("reason") == "operation" else op)
    assert (
        output["status"] == {0: "ok", 2: "invalid", 3: "blocked", 127: "blocked"}[code]
    )
    if op in (COMPARE, CHECK) and isinstance(data, dict) and code in (0, 2):
        assert_schema_agrees(root, op, raw, output)
    return output


def assert_schema_agrees(root, op, raw, output):
    packet = json.loads(raw)
    errors = list(input_validator(root, op).iter_errors(packet))
    if (not errors) != (output["status"] == "ok"):
        details = ", ".join(f"{e.json_path} {e.message}" for e in errors)
        raise AssertionError(
            f"{op} schema={details or 'valid'} runtime={output['status']} input={packet}"
        )


def documented_request(root, op):
    guide = (root / "tools" / op / "TOOL.md").read_text()
    request, response = re.findall(r"```json\n([\s\S]*?)\n```", guide)
    return request.encode(), json.loads(response)


def example(root, op):
    raw, response = documented_request(root, op)
    return json.loads(raw)["input"], response


def replay_examples(root):
    for op in (COMPARE, CHECK):
        raw, response = documented_request(root, op)
        actual = invoke(root, op, raw)
        assert_schema_agrees(root, op, raw, actual)
        assert actual == response
        data = json.loads(raw)["input"]
        module = "compare" if op == COMPARE else "check"
        direct = runpy.run_path(str(root / f"tools/{op}/scripts/{module}.py"))
        assert response["result"] == direct[module](**data)
    data, _ = example(root, COMPARE)
    data["candidate"]["unit"] = "seconds"
    assert not invoke(root, COMPARE, data)["result"]["comparable"]
    data, _ = example(root, CHECK)
    data["evidence"][0]["metric"] = "other"
    assert invoke(root, CHECK, data)["result"]["overall"] == "unknown"
    data["evidence"][0].update(metric="duration", value=9)
    data["traces"]["A"] = [8, 9]
    assert invoke(root, CHECK, data)["result"]["overall"] == "pass"


@pytest.mark.parametrize("op", [COMPARE, CHECK])
def test_input_schema_and_launcher_reject_wrong_envelopes(runtime, op):
    data, _ = example(runtime, op)
    other, _ = example(runtime, CHECK if op == COMPARE else COMPARE)
    missing_fields = [
        {"v": 1, "input": {k: v for k, v in data.items() if k != key}}
        for key in data
        if key != "traces" or op == COMPARE
    ]
    for packet in (
        {"v": 1},
        {"input": data},
        {"v": 1, "input": data, "authorized": True},
        {"v": True, "input": data},
        {"v": 2, "input": data},
        {"v": 1, "input": other},
        *missing_fields,
    ):
        raw = json.dumps(packet).encode()
        result = invoke(runtime, op, raw, code=2)
        assert result["reason"] == "invalid_request"
        assert_schema_agrees(runtime, op, raw, result)

    # JSON Schema sees an integral number, the launcher requires an int literal.
    decimal = {"v": 1.0, "input": data}
    input_validator(runtime, op).validate(decimal)
    assert (
        invoke(runtime, op, json.dumps(decimal).encode(), code=2)["reason"]
        == "invalid_request"
    )


@pytest.mark.parametrize("op", [COMPARE, CHECK])
def test_schema_drift_is_detected_in_installed_copy(runtime, op):
    raw, _ = documented_request(runtime, op)
    actual = invoke(runtime, op, raw)
    assert_schema_agrees(runtime, op, raw, actual)
    path = runtime / "tools" / op / "input.schema.json"
    schema = json.loads(path.read_text())
    schema["$defs"]["observation"]["properties"]["metric"]["type"] = "boolean"
    path.write_text(json.dumps(schema))
    with pytest.raises(AssertionError, match="metric"):
        assert_schema_agrees(runtime, op, raw, actual)


def test_custom_conditions_and_trace_ids_are_preserved(runtime):
    for op in (COMPARE, CHECK):
        data, _ = example(runtime, op)
        records = (
            [data["baseline"], data["candidate"]]
            if op == COMPARE
            else data["requirements"] + data["evidence"]
        )
        for record in records:
            record["metric"] = "project.runtime"
            record["conditions"]["workload"] = {"batch": 7}
            if record.get("source") == "#/traces/A":
                record["source"] = "#/traces/run-17"
        data["traces"]["run-17"] = data["traces"].pop("A")
        result = invoke(runtime, op, data)["result"]
        if op == COMPARE:
            assert result["delta"] == -3
        else:
            assert result["overall"] == "fail"


def test_typed_evidence_with_object_snapshot_needs_no_series(runtime):
    version = {"head": "example", "diff": "clean"}
    shared = {"claim": "reached", "metric": "event", "unit": "boolean"}
    item: dict[str, object] = dict(
        shared,
        source="fixture://run",
        kind="observation",
        status="ran",
        snapshot=version,
        value=True,
    )
    data = {
        "requirements": [dict(shared, op="==", expected=True)],
        "criteria": {"source": "contract#event"},
        "evidence": [item],
        "snapshot": version,
    }
    assert invoke(runtime, CHECK, data)["result"]["overall"] == "pass"
    item["value"] = 1
    assert invoke(runtime, CHECK, data)["result"]["overall"] == "unknown"
    item["author_only"] = 1
    assert invoke(runtime, CHECK, data, code=2)["reason"] == "invalid_request"


def test_clean_copy_and_hostile_project(runtime, monkeypatch):
    project = Path.cwd()
    venv = project / ".venv"
    bin_dir = venv / "bin"
    bin_dir.mkdir(parents=True)
    for name in ("python3", "python3.14", "uv"):
        bait = bin_dir / name
        bait.write_text("#!/bin/sh\ntouch ran-bait\nexit 1\n")
        bait.chmod(0o755)
    for name in ("math", "json", "sitecustomize", "runtime"):
        (project / f"{name}.py").write_text("raise RuntimeError('shadow module')")
    monkeypatch.setenv("PYTHONPATH", str(project))
    monkeypatch.setenv("VIRTUAL_ENV", str(venv))
    monkeypatch.setenv("PATH", f".:{bin_dir}:" + os.environ["PATH"])
    (runtime / "scripts/rsi/storage/quota.py").unlink()
    alias = project.parent / "aliased skill"
    alias.symlink_to(runtime)
    before = manifest(runtime), manifest(project)
    replay_examples(alias)
    assert (manifest(runtime), manifest(project)) == before
    assert not list(runtime.rglob("__pycache__"))


@pytest.mark.parametrize("version", ["3.12", "3.13", "3.14"])
def test_real_managed_python_offline(installed, monkeypatch, version):
    installs = sorted(p for p in MANAGED.glob(f"cpython-{version}.*-*") if p.is_dir())
    if not installs:
        pytest.skip(f"no installed uv-managed CPython {version}")
    prefix = installs[-1]
    managed = uv_home(monkeypatch)
    assert (
        invoke(installed, COMPARE, probe=True, code=127)["reason"] == "runtime_missing"
    )
    expose_python(managed / prefix.name, prefix, version)
    info = invoke(installed, COMPARE, probe=True)
    assert info["probe"] is True and info["runtime"].startswith(version + ".")
    replay_examples(installed)
    if version != "3.14":
        assert (
            invoke(installed, "dispatch-preflight", code=127)["reason"]
            == "runtime_missing"
        )


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"broken",
        b'{"v":1,"v":1,"input":{}}',
        b'{"v":true,"input":{}}',
        b'{"v":2,"input":{}}',
        b'{"v":1,"input":{"traces":NaN}}',
        b'{"v":1,"input":{"traces":1e999}}',
        b'{"v":1,"input":{"baseline":{},"candidate":{},"traces":{},"authorized":true}}',
        b'{"v":1,"input":{"baseline":{},"candidate":{},"traces":{}}}'
        + b" " * (1 << 20),
        b'{"v":1,"input":{}} trailing',
        b"\xff",
    ],
    ids=[
        "empty",
        "broken",
        "duplicate",
        "boolean",
        "version",
        "nan",
        "overflow",
        "unknown",
        "large",
        "trailing",
        "encoding",
    ],
)
def test_malformed_input_cannot_run(runtime, raw):
    assert invoke(runtime, COMPARE, raw, code=2)["reason"] == "invalid_request"


def test_numeric_difference_alone_is_not_a_verified_measurement(runtime):
    data, _ = example(runtime, COMPARE)
    for role, value in (("baseline", 50), ("candidate", 40)):
        item = data[role]
        item["value"] = value
        data["traces"][item["source"].split("/")[-1]] = [value]
    numbers = {
        role: {field: data[role][field] for field in ("metric", "unit", "value")}
        for role in ("baseline", "candidate")
    }
    for incomplete in (dict(numbers, traces={}), dict(data, traces={})):
        result = invoke(runtime, COMPARE, incomplete)["result"]
        assert not result["comparable"] and result["gaps"] and "delta" not in result
    result = invoke(runtime, COMPARE, data)["result"]
    assert result["comparable"] and result["delta"] == -10 and result["unit"] == "ms"


def test_rejects_wrong_types_without_turning_missing_evidence_into_failure(runtime):
    data, _ = example(runtime, COMPARE)
    data["candidate"]["value"] = True
    assert invoke(runtime, COMPARE, data, code=2)["reason"] == "invalid_request"
    del data["candidate"]["value"]
    result = invoke(runtime, COMPARE, data)["result"]
    assert not result["comparable"] and "candidate.value" in result["gaps"]
    assert "delta" not in result
    data, _ = example(runtime, CHECK)
    data["evidence"][0]["authorized"] = True
    assert invoke(runtime, CHECK, data, code=2)["reason"] == "invalid_request"


@pytest.mark.parametrize("field", ["method", "statistic"])
def test_trace_conditions_distinguish_invalid_input_from_incomplete_evidence(
    runtime, field
):
    data, _ = example(runtime, CHECK)
    item = data["evidence"][0]
    item["conditions"][field] = True
    assert invoke(runtime, CHECK, data, code=2)["reason"] == "invalid_request"
    del item["conditions"][field]
    del data["requirements"][0]["conditions"][field]
    assert invoke(runtime, CHECK, data)["result"]["overall"] == "unknown"

    data, _ = example(runtime, COMPARE)
    data["candidate"]["conditions"][field] = 1
    assert invoke(runtime, COMPARE, data, code=2)["reason"] == "invalid_request"
    for key in ("baseline", "candidate"):
        del data[key]["conditions"][field]
    result = invoke(runtime, COMPARE, data)["result"]
    assert not result["comparable"] and "delta" not in result


def test_missing_or_redirected_trace_helper_blocks_both_tools(runtime):
    helper = runtime / "scripts/observations.py"
    helper.unlink()
    for op in (COMPARE, CHECK):
        assert (
            invoke(runtime, op, probe=True, code=3)["reason"] == "resource_unavailable"
        )
    other = Path.cwd() / "other.py"
    other.write_text("open('unexpected', 'w').close()")
    helper.symlink_to(other)
    for op in (COMPARE, CHECK):
        assert (
            invoke(runtime, op, probe=True, code=3)["reason"] == "resource_unavailable"
        )
    assert not (Path.cwd() / "unexpected").exists()


def test_probe_does_not_process_input_or_follow_redirected_runner(runtime):
    info = invoke(runtime, CHECK, b"invalid input", probe=True)
    assert info["probe"] and "result" not in info
    runner = runtime / "scripts/runtime.py"
    outside = Path.cwd() / "untrusted.py"
    runner.rename(outside)
    runner.symlink_to(outside)
    assert invoke(runtime, CHECK, probe=True, code=3)["reason"] == "installation"


def test_no_runtime_and_no_recovery_by_switching_install(installed, monkeypatch):
    monkeypatch.setenv("PATH", "")
    assert invoke(installed, CHECK, code=127)["reason"] == "runtime_missing"
    assert not list(Path.home().iterdir())
    (installed / "scripts/runtime.py").unlink()
    assert invoke(installed, CHECK, code=3)["reason"] == "installation"


def test_missing_or_redirected_tool_does_not_run(runtime):
    target = runtime / "tools/check-evidence/scripts/check.py"
    target.unlink()
    assert invoke(runtime, CHECK, code=3)["reason"] == "resource_missing"
    external = Path.cwd() / "bad.py"
    external.write_text("open('unexpected', 'w').close()")
    target.symlink_to(external)
    assert invoke(runtime, CHECK, code=3)["reason"] == "resource_missing"
    assert not (Path.cwd() / "unexpected").exists()
    assert invoke(runtime, COMPARE, probe=True)["probe"]


def test_data_never_becomes_an_operation(runtime):
    before = set(Path.home().rglob("*"))
    for op in (
        "rsi-claim",
        "memory-update",
        "../scripts/run.sh",
        "$(touch unexpected)",
        "apply_candidate",
    ):
        assert (
            invoke(runtime, op, {"authorized": True}, code=2)["reason"] == "operation"
        )
    data, _ = example(runtime, COMPARE)
    for obs in ("baseline", "candidate"):
        data[obs]["conditions"]["note"] = "$(touch unexpected)"
    assert invoke(runtime, COMPARE, data)["result"]["delta"] == -3
    assert not list(Path.cwd().iterdir())
    assert set(Path.home().rglob("*")) == before


def test_preflight_and_receipt_are_data_only(runtime):
    before = set(Path.home().rglob("*"))
    config = dict(model="m", effort="low", tools=["read"])
    request = dict(
        **config,
        operation_id="op",
        snapshot="base",
        role="worker",
        action="inspect",
        writes=[],
        budget=1,
        evidence=["trace"],
    )
    caps = dict(
        source="host",
        host_version="1",
        queried_at=datetime.now(UTC).isoformat(),
        candidates=[config],
    )
    grants = dict(source="user", actions=["inspect"], tools=["read"], budget=1)
    payload = dict(request=request, capabilities=caps, grants=grants, active=[])
    assert (
        invoke(runtime, "dispatch-preflight", payload)["result"]["decision"] == "allow"
    )
    grants["revoked"] = True
    assert (
        invoke(runtime, "dispatch-preflight", payload)["result"]["decision"] == "deny"
    )
    assert invoke(runtime, "dispatch-preflight", dict(payload, now="fake"), code=2)
    reply = dict(request=request, selected=config, reply=None)
    assert (
        invoke(runtime, "dispatch-record-reply", reply)["result"]["status"] == "unknown"
    )
    assert not list(Path.cwd().iterdir()) and set(Path.home().rglob("*")) == before


def test_validate_and_match_do_not_grant_authority(runtime):
    before = set(Path.home().rglob("*"))
    spec = {"q": {"type": "predicate"}}
    data = dict(spec=spec, response={"answers": {"q": True}})
    assert invoke(runtime, "judge-validate", data)["result"]["all_supported"]
    bad = invoke(runtime, "judge-validate", dict(spec=spec, response="PRIVATE"))
    assert bad["result"]["status"] == "error" and "PRIVATE" not in str(bad)
    artifacts = dict(candidate="A", purpose="compare")
    prepared = invoke(
        runtime,
        "evaluation-prepare",
        dict(snapshot=SNAPSHOT, allowed=list(artifacts), artifacts=artifacts),
    )
    assert prepared["result"]["status"] == "ready"
    payload = dict(
        snapshot=SNAPSHOT,
        response=dict(snapshot=SNAPSHOT, result="pass", limitations=[]),
    )
    assert invoke(runtime, "evaluation-match", payload)["result"]["status"] == "matched"
    other = dict(payload, snapshot=dict(SNAPSHOT, head="other"))
    assert invoke(runtime, "evaluation-match", other)["result"]["formal"] == "unknown"
    assert not list(Path.cwd().iterdir()) and set(Path.home().rglob("*")) == before


FORMAL = ROOT / "tests/fixtures/formal"
requires_tlc = pytest.mark.skipif(
    not os.getenv("SAMSARA_TLC_JAR") or not os.getenv("SAMSARA_JAVA"),
    reason="opt-in TLC 1.7.4 and Java",
)
requires_lean = pytest.mark.skipif(
    not os.getenv("SAMSARA_LEAN_ROOT"),
    reason="opt-in Lean 4.34.1",
)


def formal(root, op, *args, code=0):
    before = manifest(root)
    run = subprocess.run(
        ["/bin/sh", str(root / "scripts/run.sh"), "--formal", op, *args],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=150,
    )
    assert manifest(root) == before
    assert run.returncode == code, (run.stdout, run.stderr)
    report = json.loads(run.stdout)
    assert report["op"] == op and report["v"] == 1
    assert report["status"] == {0: "ok", 2: "invalid", 3: "blocked"}[code]
    return report["result"] if code == 0 else report


def test_formal_mode_is_separate_and_fails_closed(runtime, monkeypatch):
    monkeypatch.delenv("SAMSARA_TLC_JAR", raising=False)
    monkeypatch.delenv("SAMSARA_LEAN_ROOT", raising=False)
    spec, cfg = FORMAL / "Claim.tla", FORMAL / "Claim.cfg"
    for op in ("tla-check", "lean-check"):
        assert (
            invoke(runtime, op, {"authorized": True}, code=2)["reason"] == "operation"
        )
    assert (
        formal(runtime, "tla-check", spec, cfg, "Other", code=2)["reason"]
        == "rule_mismatch"
    )
    assert (
        formal(runtime, "tla-check", spec, cfg, "Exclusive", code=3)["reason"]
        == "missing_SAMSARA_TLC_JAR"
    )
    monkeypatch.setenv("SAMSARA_TLC_JAR", str(cfg))
    assert (
        formal(runtime, "tla-check", spec, cfg, "Exclusive", code=3)["reason"]
        == "tlc_version"
    )
    assert (
        formal(
            runtime,
            "lean-check",
            FORMAL / "Capacity.lean",
            "Samsara.reservedPeak",
            code=3,
        )["reason"]
        == "missing_SAMSARA_LEAN_ROOT"
    )
    assert not list(Path.cwd().iterdir())


@requires_tlc
def test_model_and_double_claim_counterexample(runtime):
    spec, cfg = FORMAL / "Claim.tla", FORMAL / "Claim.cfg"
    good = formal(runtime, "tla-check", spec, cfg, "Exclusive")
    assert good["status"] == "pass" and good["distinct_states"] == 8, good
    mutant = Path.cwd() / spec.name
    mutant.write_text(spec.read_text().replace(r"/\ active = {}", r"/\ TRUE"))
    bad = formal(runtime, "tla-check", mutant, cfg, "Exclusive")
    assert bad["status"] == "fail" and bad["violation"] == "invariant", bad
    assert len(bad["trace"]) == 3
    assert "Exclusive" in bad["finding"]
    assert bad["spec_sha256"] != good["spec_sha256"]
    assert not (Path.cwd() / "states").exists()
    replay_double_claim(runtime, bad["trace"])


def replay_double_claim(runtime, trace):
    states = []
    for step in trace:
        active = re.search(r"\bactive = \{([^}]*)\}", step)
        assert active, step
        states.append(set(json.loads(f"[{active[1]}]")))
    initial, single, both = states
    assert initial == set() and len(single) == 1 and single < both == {"A", "B"}
    (first,) = single
    (second,) = both - single

    inbox_class = runpy.run_path(str(runtime / "scripts/rsi/workflow.py"))["Inbox"]
    logs = Path.cwd() / "logs"
    logs.mkdir()
    inbox = inbox_class(logs, "claim-replay")
    source = json.loads((ROOT / "tests/fixtures/improvement.json").read_text())[
        "method_defect"
    ]
    context = {"snapshot": "fixture", "environment": "isolated"}
    pending = inbox.capture(source, authorized=True, **context)
    assert pending["status"] == "pending"
    item = pending["id"]
    for actor, expected in ((first, "claimed"), (second, "busy")):
        result = inbox.enter(
            explicit=True,
            main_agent=True,
            mode="manual",
            session=actor,
            item=item,
            replay=lambda ref, refs: {**context, "verified": True},
        )
        assert result["status"] == expected, result
        assert inbox.inspect(item)["claim"]["owner"] == first


@requires_tlc
@pytest.mark.parametrize(
    ("next_step", "extra", "status", "reason"),
    [
        ("x' = x", "", "pass", None),
        ("FALSE /\\ x' = x", "", "fail", "deadlock"),
        ("x' = x", "PROPERTY Eventually", "fail", "temporal_property"),
        ("x' = x", "", "unknown", "empty"),
    ],
)
def test_tlc_boundaries(runtime, next_step, extra, status, reason):
    initial = "x \\in {}" if reason == "empty" else "x = 0"
    spec = Path.cwd() / "Progress.tla"
    cfg = spec.with_suffix(".cfg")
    spec.write_text(
        f"---- MODULE Progress ----\nVARIABLE x\nInit == {initial}\nNext == {next_step}\nSafe == x = 0\nEventually == <> (x = 1)\n====\n"
    )
    cfg.write_text(f"INIT Init\nNEXT Next\nINVARIANT Safe\n{extra}\n")
    rules = ["Safe", "Eventually"] if extra else ["Safe"]
    result = formal(runtime, "tla-check", spec, cfg, *rules)
    assert result["status"] == status, result
    if status == "fail":
        assert result["violation"] == reason and result["trace"]
    if reason == "empty":
        assert result["exit"] == 0


@requires_lean
def test_lean_compiles_and_identifies_exact_statement(runtime, monkeypatch):
    monkeypatch.setenv("STATECHART_LEAN_REPLAY", "untrusted.json")
    result = formal(
        runtime, "lean-check", FORMAL / "Capacity.lean", "Samsara.reservedPeak"
    )
    assert result["status"] == "pass" and result["axioms"] == [], result
    assert "allocated" in result["statement"]
    assert not list(Path.cwd().iterdir())


@requires_lean
@pytest.mark.parametrize(
    ("declaration", "target", "expected"),
    [
        (
            "theorem gap : False := by sorry\ntheorem target : False := gap",
            "target",
            "sorryAx",
        ),
        (
            "axiom arbitrary : False\ntheorem target : False := arbitrary",
            "target",
            "arbitrary",
        ),
        ("theorem target : 1 + 1 = 2 := by native_decide", "target", "_native"),
        ("def target : Nat := 1", "target", "audit_error"),
        ("theorem ok : True := trivial", "target", "audit_error"),
        ("theorem ok : True := trivial", "Nat.add_comm", "audit_error"),
        ("theorem target : False := by exact True.intro", "target", "compile_error"),
    ],
)
def test_lean_never_accepts_unproven_targets(runtime, declaration, target, expected):
    path = Path.cwd() / "Case.lean"
    path.write_text(declaration + "\n")
    result = formal(runtime, "lean-check", path, target)
    if expected.endswith("_error"):
        assert result["status"] == "unknown" and result["reason"] == expected, result
    else:
        assert result["status"] == "fail" and any(
            expected in ax for ax in result["rejected_axioms"]
        ), result
    assert not list(Path.cwd().glob("*.olean"))
