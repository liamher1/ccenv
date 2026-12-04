import json

import pytest

from ccenv.ops import apply_profile, cmd_apply
from ccenv.state import read_state
from tests.conftest import make_profile


def test_creates_symlinks(fake_dirs):
    make_profile(fake_dirs["profiles_dir"], "dev")

    managed = apply_profile("dev")

    claude_dir = fake_dirs["claude_dir"]
    assert "CLAUDE.md" in managed
    assert "skills/dev-skill" in managed

    claude_md = claude_dir / "CLAUDE.md"
    assert claude_md.is_symlink()
    assert "dev instructions" in claude_md.read_text()

    skill_link = claude_dir / "skills" / "dev-skill"
    assert skill_link.is_symlink()
    assert (skill_link / "SKILL.md").exists()


def test_mcp_written_as_file_not_symlink(fake_dirs):
    profiles_dir = fake_dirs["profiles_dir"]
    md = profiles_dir / "dev-claude.md"
    md.write_text("# dev\n")
    (profiles_dir / "dev.yaml").write_text(
        "instructions: dev-claude.md\n"
        "mcp:\n"
        "  srv:\n"
        "    command: npx srv\n"
    )

    managed = apply_profile("dev")

    mcp_path = fake_dirs["claude_dir"] / "mcp.json"
    assert "mcp.json" in managed
    assert mcp_path.is_file()
    assert not mcp_path.is_symlink()
    data = json.loads(mcp_path.read_text())
    assert data["mcpServers"]["srv"]["command"] == "npx srv"


def test_resolves_secrets_from_env_file(fake_dirs):
    fake_dirs["env_file"].write_text("MY_TOKEN=secret123\n")
    profiles_dir = fake_dirs["profiles_dir"]
    md = profiles_dir / "dev-claude.md"
    md.write_text("# dev\n")
    (profiles_dir / "dev.yaml").write_text(
        "instructions: dev-claude.md\n"
        "mcp:\n"
        "  srv:\n"
        "    command: npx srv\n"
        "    env:\n"
        '      TOKEN: "${MY_TOKEN}"\n'
    )

    apply_profile("dev")

    mcp_path = fake_dirs["claude_dir"] / "mcp.json"
    data = json.loads(mcp_path.read_text())
    assert data["mcpServers"]["srv"]["env"]["TOKEN"] == "secret123"


def test_missing_profile_raises(fake_dirs):
    with pytest.raises(FileNotFoundError, match="Profile 'nope' not found"):
        apply_profile("nope")


def test_cmd_apply_updates_state(fake_dirs):
    make_profile(fake_dirs["profiles_dir"], "dev")

    cmd_apply("dev")

    state = read_state()
    assert state["active_profile"] == "dev"
    assert "CLAUDE.md" in state["managed_paths"]
    assert "skills/dev-skill" in state["managed_paths"]
