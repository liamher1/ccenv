import pytest
import ccenv.config as config


@pytest.fixture(scope="session")
def _symlinks_available(tmp_path_factory):
    p = tmp_path_factory.mktemp("probe")
    link = p / "link"
    target = p / "target"
    target.write_text("x")
    try:
        link.symlink_to(target)
        return True
    except OSError:
        return False


@pytest.fixture
def require_symlinks(_symlinks_available):
    if not _symlinks_available:
        pytest.skip("symlinks not available (enable Developer Mode on Windows)")


@pytest.fixture
def fake_dirs(tmp_path, monkeypatch, require_symlinks):
    ccenv_dir = tmp_path / ".ccenv"
    profiles_dir = ccenv_dir / "profiles"
    state_file = ccenv_dir / "state.json"
    env_file = ccenv_dir / ".env"
    claude_dir = tmp_path / ".claude"

    profiles_dir.mkdir(parents=True)
    claude_dir.mkdir()

    monkeypatch.setattr(config, "CCENV_DIR", ccenv_dir)
    monkeypatch.setattr(config, "PROFILES_DIR", profiles_dir)
    monkeypatch.setattr(config, "STATE_FILE", state_file)
    monkeypatch.setattr(config, "ENV_FILE", env_file)
    monkeypatch.setattr(config, "CLAUDE_DIR", claude_dir)

    return {
        "ccenv_dir": ccenv_dir,
        "profiles_dir": profiles_dir,
        "state_file": state_file,
        "env_file": env_file,
        "claude_dir": claude_dir,
    }


def make_profile(profiles_dir, name, *, with_skills=True, mcp_token_var=None):
    """Create a minimal profile + its supporting files."""
    md = profiles_dir / f"{name}-claude.md"
    md.write_text(f"# {name} instructions\n")

    lines = [f"instructions: {name}-claude.md\n"]

    if with_skills:
        skill_dir = profiles_dir / f"{name}-skill"
        skill_dir.mkdir(exist_ok=True)
        (skill_dir / "SKILL.md").write_text(f"# {name} skill\n")
        lines += ["skills:\n", f"  - {name}-skill\n"]

    if mcp_token_var:
        lines += [
            "mcp:\n",
            "  srv:\n",
            "    command: npx srv\n",
            "    env:\n",
            f'      TOKEN: "${{{mcp_token_var}}}"\n',
        ]
    elif mcp_token_var is not None:
        lines += ["mcp:\n", "  srv:\n", "    command: npx srv\n"]

    (profiles_dir / f"{name}.yaml").write_text("".join(lines))
