from unittest.mock import Mock

import pytest

from tools.verification import service
from tools.verification.service import check


@pytest.fixture
def history():
    return [
        {"request": "GET /health", "status": 200, "body": '{ "status": "ok" }'},
        {"request": "GET /", "status": 404, "body": ""},
        {"request": "POST /health", "status": 404, "body": ""},
        {"request": "GET /health/details", "status": 404, "body": ""},
        {"request": "GET /health", "status": 200, "body": '{"status":"ok"}'},
    ]


@pytest.mark.parametrize(
    "step,change,reason",
    [
        (1, {"status": 302}, "health_response"),
        (1, {"body": "ok"}, "health_response"),
        (2, {"body": "changed"}, "preserve_routes"),
        (3, {"status": 200}, "preserve_routes"),
        (4, {"status": 200}, "preserve_routes"),
        (5, {"body": '{"status":"error"}'}, "health_response"),
    ],
)
def test_corrupt_one_response(history, step, change, reason):
    assert check(history)["status"] == "pass"
    history[step - 1].update(change)
    result = check(history)
    assert (result["status"], result["reason"], result["step"]) == (
        "fail",
        reason,
        step,
    )


def test_missing_or_out_of_order_is_not_success(history):
    assert check(history[:-1])["status"] == "unknown"
    assert check(history[::-1])["status"] == "unknown"
    history[0] = {"request": "GET /health", "error": "TimeoutError"}
    assert check(history)["status"] == "unknown"
    history[1]["status"] = 200
    result = check(history)
    assert result["status"] == "fail" and result["gaps"] == [1]


def test_missing_runtime_is_not_a_service_verdict(tmp_path, monkeypatch):
    server = tmp_path / "server.js"
    server.write_text("")
    monkeypatch.setattr(service, "build_image", Mock(side_effect=FileNotFoundError))
    result = service.verify(server)
    assert result["status"] == "unknown" and result["image"] is None
