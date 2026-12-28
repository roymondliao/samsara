from unittest.mock import Mock

import pytest

from tools.verification import images


@pytest.fixture
def project(tmp_path, monkeypatch):
    metadata = tmp_path / "pyproject.toml"
    metadata.write_text('[project]\nversion = "2.0.0-rc.1"\n')
    monkeypatch.setattr(images, "PYPROJECT", metadata)
    monkeypatch.setattr(images, "ROOT", tmp_path)
    return metadata


def test_versioned_image_reuse_and_invalidation(project, monkeypatch):
    recipe = project.parent / "Dockerfile"
    recipe.write_text("FROM scratch\n")
    docker = Mock(side_effect=["", "first", "first", "", "edited", "", "next"])
    monkeypatch.setattr(images, "docker", docker)

    assert images.build_image() == "first"
    assert images.build_image() == "first"
    lookup, build, reuse = docker.call_args_list
    assert lookup == reuse
    tag = "samsara-verification:2.0.0-rc.1"
    assert f"reference={tag}" in lookup.args
    assert build.args[build.args.index("--tag") + 1] == tag
    assert build.args[-1] == "-" and build.kwargs["stdin"] == recipe.read_text()
    label = build.args[build.args.index("--label") + 1]
    assert f"label={label}" in lookup.args

    recipe.write_text("FROM scratch\nUSER 10001\n")
    assert images.build_image() == "edited"
    assert f"label={label}" not in docker.call_args_list[-2].args
    assert label not in docker.call_args_list[-1].args

    project.write_text('[project]\nversion = "2.0.0"\n')
    assert images.build_image() == "next"
    assert "reference=samsara-verification:2.0.0" in docker.call_args_list[-2].args
    assert "samsara-verification:2.0.0" in docker.call_args_list[-1].args


def test_unsupported_version_never_falls_back_to_latest(project, monkeypatch):
    (project.parent / "Dockerfile").write_text("FROM scratch\n")
    project.write_text('[project]\nversion = "1.0.0+local"\n')
    docker = Mock()
    monkeypatch.setattr(images, "docker", docker)
    with pytest.raises(ValueError, match="project.version"):
        images.build_image()
    docker.assert_not_called()
