"""Resolve the single versioned Samsara verification image to a local ID."""

import hashlib
import re
import subprocess
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYPROJECT = ROOT.parents[1] / "pyproject.toml"


def docker(*args: str, stdin: str = "", timeout: int = 30) -> str:
    return subprocess.run(
        ["docker", *args],
        input=stdin,
        text=True,
        stdout=subprocess.PIPE,
        timeout=timeout,
        check=True,
    ).stdout.strip()


def build_image() -> str:
    recipe = (ROOT / "Dockerfile").read_text()
    with PYPROJECT.open("rb") as project:
        version = tomllib.load(project)["project"]["version"]
    if not isinstance(version, str) or not re.fullmatch(
        r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,127}", version
    ):
        raise ValueError(f"project.version is not a valid Docker tag: {version!r}")
    name = f"samsara-verification:{version}"
    label = (
        "io.samsara.verification.dockerfile="
        + hashlib.sha256(recipe.encode()).hexdigest()
    )
    cached = docker(
        "image",
        "ls",
        "--quiet",
        "--no-trunc",
        "--filter",
        f"reference={name}",
        "--filter",
        f"label={label}",
    )
    if cached:
        return cached
    return docker(
        "build",
        "--quiet",
        "--tag",
        name,
        "--label",
        label,
        "-",
        stdin=recipe,
        timeout=600,
    )


if __name__ == "__main__":
    print(build_image())
