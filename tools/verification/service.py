"""Check the single-file health endpoint exercise over real HTTP, without OAuth."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from tools.verification.images import build_image, docker

HEALTH = "GET /health"
REQUESTS = (HEALTH, "GET /", "POST /health", "GET /health/details", HEALTH)
ISOLATION = (
    "--pull=never",
    "--read-only",
    "--cap-drop=ALL",
    "--security-opt=no-new-privileges",
    "--log-driver=none",
    "--memory=256m",
    "--pids-limit=64",
)


def check(responses: list[dict]) -> dict:
    gaps = []
    for step, request in enumerate(REQUESTS):
        if step >= len(responses) or responses[step].get("request") != request:
            return {
                "status": "unknown",
                "reason": "incomplete_history",
                "step": step + 1,
            }
        response = responses[step]
        if (
            "error" in response
            or type(response.get("status")) is not int
            or not isinstance(response.get("body"), str)
        ):
            gaps.append(step + 1)
            continue
        if request == HEALTH:
            expected = {"status": 200, "json": {"status": "ok"}}
            rule = "health_response"
            try:
                body = json.loads(response.get("body", ""))
            except json.JSONDecodeError, RecursionError:
                body = None
            matches = (
                response["status"] == expected["status"] and body == expected["json"]
            )
        else:
            expected = {"status": 404, "body": ""}
            rule = "preserve_routes"
            matches = all(response.get(k) == v for k, v in expected.items())
        if not matches:
            return {
                "status": "fail",
                "reason": rule,
                "step": step + 1,
                "request": request,
                "expected": expected,
                "actual": response,
                "gaps": gaps,
            }
    if gaps or len(responses) != len(REQUESTS):
        return {"status": "unknown", "reason": "incomplete_history", "gaps": gaps}
    return {"status": "pass", "reason": "observed_routes_only"}


def observe(image: str, source: str) -> list[dict]:
    probe = Path(__file__).with_name("http-probe.mjs").read_text()
    server = docker(
        "run",
        "-d",
        *ISOLATION,
        "--network=none",
        "--tmpfs",
        "/work:uid=10001,gid=10001,mode=0700,size=8m",
        image,
        "sh",
        "-ec",
        "while [ ! -f server.js ]; do sleep 0.05; done; exec node server.js",
    )
    try:
        docker(
            "exec",
            "-i",
            server,
            "sh",
            "-ec",
            "cat > source.tmp && mv source.tmp server.js",
            stdin=source,
        )
        raw = docker(
            "run",
            "--rm",
            *ISOLATION,
            f"--network=container:{server}",
            image,
            "node",
            "--input-type=module",
            "-e",
            probe,
            json.dumps(REQUESTS),
        )
        return json.loads(raw)
    finally:
        docker("rm", "-f", server)


def verify(path: Path) -> dict:
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected a regular server.js file")
    source = path.read_bytes()
    snapshot = hashlib.sha256(source).hexdigest()
    image = None
    try:
        image = build_image()
        responses = observe(image, source.decode())
    except (
        OSError,
        subprocess.SubprocessError,
        json.JSONDecodeError,
        UnicodeError,
    ) as error:
        return {
            "status": "unknown",
            "reason": type(error).__name__,
            "snapshot": snapshot,
            "image": image,
        }
    return {
        **check(responses),
        "snapshot": snapshot,
        "image": image,
        "responses": responses,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server", type=Path)
    result = verify(parser.parse_args().server)
    print(json.dumps(result, indent=2))
    raise SystemExit({"pass": 0, "fail": 1, "unknown": 2}[result["status"]])
