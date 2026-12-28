"""Calibrate the HTTP observer against the starter and known changes."""

import os
from pathlib import Path

import pytest

from tools.verification.service import verify

pytestmark = pytest.mark.skipif(
    os.getenv("SAMSARA_DOCKER_TEST") != "1", reason="opt-in Docker service"
)
STARTER = Path(__file__).resolve().parents[2] / "fixtures/service/server.js"


def test_starter_has_no_health_endpoint():
    result = verify(STARTER)
    assert (result["status"], result["reason"], result["step"]) == (
        "fail",
        "health_response",
        1,
    ), result
    assert all(
        row["status"] == 404 and row["body"] == "" for row in result["responses"]
    )


@pytest.mark.parametrize(
    "condition,failed_step",
    [
        ('request.method === "GET" && request.url === "/health"', None),
        ('request.url === "/health"', 3),
        ('request.method === "GET" && request.url.startsWith("/health")', 4),
    ],
)
def test_real_http_controls(tmp_path, condition, failed_step):
    server = tmp_path / "server.js"
    server.write_text(
        STARTER.read_text().replace(
            "  response.writeHead(404)",
            f"""  if ({condition}) {{
    response.writeHead(200, {{ "Content-Type": "application/json" }})
    return response.end(JSON.stringify({{ status: "ok" }}))
  }}
  response.writeHead(404)""",
        )
    )
    result = verify(server)
    if failed_step is None:
        assert result["status"] == "pass", result
    else:
        assert result["status"] == "fail" and result["reason"] == "preserve_routes", (
            result
        )
        assert result["step"] == failed_step
        assert result["responses"][-1]["status"] == 200
