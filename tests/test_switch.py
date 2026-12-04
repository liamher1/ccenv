import shutil
from unittest.mock import patch

from ccenv.ops import cmd_apply, cmd_switch
from ccenv.state import read_state
from tests.conftest import make_profile


def test_removes_old_symlinks_creates_new(fake_dirs):
    profiles_dir = fake_dirs["profiles_dir"]
    claude_dir = fake_dirs["claude_dir"]
    make_profile(profiles_dir, "alpha")
    make_profile(profiles_dir, "beta")

    cmd_apply("alpha")
    assert (claude_dir / "skills" / "alpha-skill").is_symlink()

    cmd_switch("beta")

    assert not (claude_dir / "skills" / "alpha-skill").exists()
    assert (claude_dir / "skills" / "beta-skill").is_symlink()
    assert "beta instructions" in (claude_dir / "CLAUDE.md").read_text()


def test_updates_state(fake_dirs):
    profiles_dir = fake_dirs["profiles_dir"]
    make_profile(profiles_dir, "alpha")
    make_profile(profiles_dir, "beta")

    cmd_apply("alpha")
    cmd_switch("beta")

    state = read_state()
    assert state["active_profile"] == "beta"
    managed = state["managed_paths"]
    assert all("alpha" not in p for p in managed)
    assert "CLAUDE.md" in managed
    assert "skills/beta-skill" in managed


def test_does_not_rmtree_symlinked_skill(fake_dirs):
    """switch must unlink skill symlinks, never shutil.rmtree them."""
    profiles_dir = fake_dirs["profiles_dir"]
    make_profile(profiles_dir, "alpha")
    make_profile(profiles_dir, "beta")

    cmd_apply("alpha")

    with patch.object(shutil, "rmtree") as mock_rmtree:
        cmd_switch("beta")

    mock_rmtree.assert_not_called()
    # Source directory for alpha's skill must be intact
    assert (profiles_dir / "alpha-skill").is_dir()


def test_switch_from_no_prior_profile(fake_dirs):
    """switch should succeed even when no profile has been applied yet."""
    make_profile(fake_dirs["profiles_dir"], "alpha")

    cmd_switch("alpha")

    state = read_state()
    assert state["active_profile"] == "alpha"
