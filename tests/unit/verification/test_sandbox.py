import pytest
from tools.verification.sandbox import expected_files


@pytest.mark.parametrize("host,folder", [("claude", ".claude"), ("codex", ".agents")])
def test_scope_matrix(host: str, folder: str) -> None:
    path = f"{folder}/skills/probe/SKILL.md"
    assert expected_files(host, "E0") == set()
    assert expected_files(host, "E1") == {f"/home/agent/{path}"}
    assert expected_files(host, "E2") == {f"/work/project/{path}"}
    assert expected_files(host, "E3") == expected_files(host, "E1") | expected_files(
        host, "E2"
    )
