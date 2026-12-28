"""subscription preflight rows with stand-ins. No OAuth, no Docker."""

import json

import pytest

from tools.verification import login as L

H, P = "claude", "p-01"
CHECKS_OK = dict.fromkeys(L.CHECKS, True)


class Tty:
    def __init__(self, answer="yes", tty=True):
        self.answer, self.tty = answer, tty

    def isatty(self):
        return self.tty

    def prompt(self, _):
        if self.answer is TimeoutError:
            raise TimeoutError
        return self.answer


@pytest.fixture
def store(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    return L.Store(tmp_path / "auth-records", project)


def probe(gen, **kw):
    return {
        **CHECKS_OK,
        "billing": "subscription",
        "host": H,
        "profile": P,
        "logged_in": True,
        "generation": gen,
        "same_identity": True,
        "expired": False,
        "renewed": False,
        **kw,
    }


def ready(store):
    gen = L.begin_login(store, H, P)
    assert L.confirm(store, H, P, gen, Tty()) == "preflight_pending"
    L.record_checks(store, H, P, gen, CHECKS_OK)
    return gen


class Model:
    def __init__(self, exc=None):
        self.calls, self.exc = 0, exc

    def __call__(self, round_id):
        self.calls += 1
        if self.exc:
            raise self.exc
        return {"requests": 1, "transcript": "user@example.com token=abc"}


def round_(store, probe_, model, auth=True, budget=1, cleaned=None, logs=None):
    logs = [] if logs is None else logs
    return L.run_round(
        store,
        H,
        P,
        probe_,
        {"trial_approved": auth},
        budget,
        model,
        cleaned or (lambda rid: [f"samsara-trial-{rid}-container"]),
        logs.append,
    )


def test_store_must_live_outside_project(tmp_path):
    with pytest.raises(ValueError):
        L.Store(tmp_path / "project" / "auth", tmp_path / "project")
    with pytest.raises(ValueError):
        L.Store(tmp_path / "a", tmp_path / "proj").read(H, "alice@example.com")


def test_login_command_is_for_humans_and_pinned():
    argv = L.login_container_argv("codex", P, "img@sha256:" + "0" * 64, "a" * 32)
    assert argv[:4] == ["docker", "run", "--rm", "-it"]
    assert (
        "samsara-auth-codex-p-01-" + "a" * 32 + ":/auth" in argv and argv[-1] == "login"
    )
    assert not any(v.endswith(":/home/agent") for v in argv)
    assert not any(a.startswith(("/Users", "~")) or ".claude" in a for a in argv)
    with pytest.raises(ValueError):
        L.login_container_argv("codex", P, "img:latest", "a" * 32)


@pytest.mark.parametrize(
    "make,reason",
    [
        (lambda s, g: probe(g), "first_login"),
        (lambda s, g: probe(g, logged_in=False), "logged_out_or_revoked"),
        (lambda s, g: probe(g, profile="p-02"), "other_host_or_profile"),
        (lambda s, g: probe(g, host="codex"), "other_host_or_profile"),
    ],
)
def test_login_required_rows(store, make, reason):
    gen = ready(store) if reason != "first_login" else "none"
    assert L.status(store, H, P, make(store, gen)) == ("login_required", reason)


def test_awaiting_confirmation_cancel_timeout_and_non_tty(store):
    gen = L.begin_login(store, H, P)
    assert L.status(store, H, P, probe(gen))[0] == "awaiting_user_confirmation"
    assert L.confirm(store, H, P, gen, Tty(tty=False)) == "awaiting_user_confirmation"
    assert L.confirm(store, H, P, gen, Tty("no")) == "login_required"
    assert store.read(H, P) is None
    gen = L.begin_login(store, H, P)
    assert L.confirm(store, H, P, gen, Tty(TimeoutError)) == "login_required"
    assert store.read(H, P) is None


def test_preflight_pending_and_api_fallback(store):
    gen = L.begin_login(store, H, P)
    L.confirm(store, H, P, gen, Tty())
    assert L.status(store, H, P, probe(gen))[0] == "preflight_pending"
    L.record_checks(store, H, P, gen, {**CHECKS_OK, "no_api_fallback": False})
    assert L.status(store, H, P, probe(gen)) == ("preflight_pending", "api_fallback")
    L.record_checks(store, H, P, gen, {**CHECKS_OK, "isolation": "yes"})
    assert L.status(store, H, P, probe(gen))[0] == "preflight_pending"


@pytest.mark.parametrize(
    "kw,reason",
    [
        ({"same_identity": False}, "account_changed"),
        ({"expired": True}, "expired"),
        (
            {"expired": True, "renewed": True, "same_identity": None},
            "renewal_unverified",
        ),
    ],
)
def test_account_change_expiry_and_renewal(store, kw, reason):
    gen = ready(store)
    assert L.status(store, H, P, probe(gen, **kw)) == ("login_required", reason)


def test_renewal_with_continuity_stays_ready(store):
    gen = ready(store)
    assert L.status(store, H, P, probe(gen, expired=True, renewed=True))[0] == "ready"


def test_new_generation_drops_old_confirmation(store):
    old = ready(store)
    new = L.begin_login(store, H, P)
    assert L.status(store, H, P, probe(old)) == ("login_required", "generation_changed")
    assert L.status(store, H, P, probe(new))[0] == "awaiting_user_confirmation"
    assert L.confirm(store, H, P, old, Tty()) == "login_required"


@pytest.mark.parametrize(
    "setup,kw,reason",
    [
        ("none", {}, "first_login"),
        ("ready", {"auth": False}, "no_trial_authorization"),
        ("ready", {"budget": 0}, "no_budget"),
        ("ready", {"budget": None}, "no_budget"),
    ],
)
def test_blocked_rounds_make_no_model_request(store, setup, kw, reason):
    gen = ready(store) if setup == "ready" else "x"
    model = Model()
    out = round_(store, probe(gen), model, **kw)
    assert model.calls == 0 and out["model_requests"] == 0
    assert (out["phase"], out["behavior"], out["reason"]) == (
        "blocked",
        "unknown",
        reason,
    )


def test_ready_rounds_do_not_relogin(store):
    gen = ready(store)
    model, logs = Model(), []
    for _ in range(3):
        assert round_(store, probe(gen), model, logs=logs)["phase"] == "invoked"
    assert model.calls == 3 and store.read(H, P)["generation"] == gen
    assert len({e["round"] for e in logs}) == 3


@pytest.mark.parametrize(
    "exc,execution",
    [
        (None, "completed"),
        (TimeoutError(), "timeout"),
        (KeyboardInterrupt(), "interrupted"),
    ],
)
def test_cleanup_scope_and_logs_without_secrets(store, exc, execution):
    gen = ready(store)
    logs = []
    out = round_(store, probe(gen), Model(exc), logs=logs)
    assert out["execution"] == execution
    assert out["cleaned"] == [f"samsara-trial-{out['round']}-container"]
    text = json.dumps(logs)
    assert set(logs[0]) <= set(L.LOG_KEYS)
    assert (
        "example.com" not in text and "token=" not in text and "transcript" not in text
    )


def test_out_of_scope_cleanup_is_flagged(store):
    gen = ready(store)
    out = round_(
        store, probe(gen), Model(), cleaned=lambda rid: ["samsara-auth-claude-p-01"]
    )
    assert out["reason"] == "cleanup_out_of_scope"


def test_remove_profile_clears_record(store):
    ready(store)
    store.remove(H, P)
    assert L.status(store, H, P, probe("any")) == ("login_required", "first_login")


def test_revocation_persists_and_missing_probe_blocks(store):
    gen = ready(store)
    model = Model()
    round_(store, probe(gen, isolation=None), model)
    round_(store, probe(gen, billing="api"), model)
    round_(store, probe(gen, logged_in=False), model)
    result = round_(store, probe(gen), model)
    assert model.calls == 0 and result["state"] == "login_required"


@pytest.mark.parametrize("host", ["claude", "codex"])
@pytest.mark.parametrize("confirmed", [False, True])
def test_manual_terminal_docker_sequence(tmp_path, monkeypatch, host, confirmed):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setattr(L._Tty, "isatty", lambda self: True)
    answers = iter(["yes", "yes" if confirmed else "no"])
    monkeypatch.setattr(L._Tty, "prompt", lambda self, text: next(answers))
    commands = []
    monkeypatch.setattr(L.subprocess, "run", lambda argv, **kw: commands.append(argv))
    assert L.main(["login", host, P, "--image", "cli@sha256:" + "a" * 64]) == int(
        not confirmed
    )
    name = commands[0][-1]
    assert commands[0][:3] == ["docker", "volume", "create"]
    for cmd in commands[1:3]:
        assert name + ":/auth" in cmd and "--log-driver=none" in cmd
        assert all(str(tmp_path) not in arg for arg in cmd)
    assert commands[2][-1] == "status"
    if confirmed:
        assert len(commands) == 3
    else:
        assert commands[-1] == ["docker", "volume", "rm", name]
