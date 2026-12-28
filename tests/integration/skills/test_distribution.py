"""Check the shared skill paths without installing into a user profile."""

import json
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]


def read_json(name: str) -> dict:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def test_host_manifests_share_the_same_skill_source() -> None:
    skills = ROOT / "skills"
    assert skills.is_dir()
    for host in ("claude", "codex"):
        marketplace = read_json(
            ".claude-plugin/marketplace.json"
            if host == "claude"
            else ".agents/plugins/marketplace.json"
        )
        assert marketplace["name"] == "samsara-marketplace"
        (plugin,) = [p for p in marketplace["plugins"] if p["name"] == "samsara"]
        source = plugin["source"]
        if host == "codex":
            assert source["source"] == "local"
        base = ROOT / (source if host == "claude" else source["path"])
        assert base.resolve().is_relative_to(ROOT)
        manifest = read_json(f"{base.relative_to(ROOT)}/.{host}-plugin/plugin.json")
        assert manifest["name"] == plugin["name"]
        assert (
            manifest["version"]
            == tomllib.loads((ROOT / "pyproject.toml").read_text())["project"][
                "version"
            ]
        )
        assert not {"hooks", "commands", "mcpServers"} & (
            plugin.keys() | manifest.keys()
        )
        assert (base / manifest.get("skills", "skills")).resolve() == skills


def test_discoverable_skills_have_unique_names_and_descriptions():
    names = set()
    for path in (ROOT / "skills").rglob("SKILL.md"):
        assert path.parent.parent == ROOT / "skills"
        prefix, header, body = path.read_text().split("---", 2)
        assert not prefix and body.strip()
        meta = yaml.safe_load(header)
        assert meta["name"] == path.parent.name and meta["name"] not in names
        assert isinstance(meta["description"], str) and meta["description"].strip()
        names.add(meta["name"])
    assert names == {"samsara"}


def test_skill_installation_no_longer_exports_a_python_cli() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    assert not project.get("scripts")
    assert not project["dependencies"]
