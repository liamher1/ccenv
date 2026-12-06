"""Core operations: apply/switch profiles, manage ~/.claude/ symlinks and mcp.json."""
import json
import shutil
from pathlib import Path

import ccenv.config as _config
from ccenv.profile import load_env_file, load_profile, resolve_secrets
from ccenv.state import read_state, write_state


def _safe_delete(path: Path) -> None:
    """Delete path safely: symlink check must come before is_dir to avoid rmtree on a linked dir."""
    if path.is_symlink():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        path.unlink()


def delete_managed_paths(managed_paths: list[str]) -> None:
    """Remove each relative path under ~/.claude/ that was recorded in state.json."""
    for rel in managed_paths:
        _safe_delete(_config.CLAUDE_DIR / rel)


def apply_profile(name: str) -> list[str]:
    """Symlink CLAUDE.md and skill dirs, write mcp.json; returns list of managed relative paths."""
    data = load_profile(name)
    env = load_env_file()
    managed: list[str] = []

    _config.CLAUDE_DIR.mkdir(parents=True, exist_ok=True)

    instructions_rel = data.get("instructions")
    if instructions_rel:
        src = (_config.PROFILES_DIR / instructions_rel).resolve()
        if not src.exists():
            raise FileNotFoundError(f"Instructions file not found: {src}")
        dst = _config.CLAUDE_DIR / "CLAUDE.md"
        _safe_delete(dst)
        dst.symlink_to(src)
        managed.append("CLAUDE.md")

    for skill_name in data.get("skills") or []:
        src = (_config.PROFILES_DIR / skill_name).resolve()
        if not src.exists():
            raise FileNotFoundError(f"Skill directory not found: {src}")
        skills_dir = _config.CLAUDE_DIR / "skills"
        skills_dir.mkdir(exist_ok=True)
        dst = skills_dir / skill_name
        _safe_delete(dst)
        dst.symlink_to(src)
        managed.append(f"skills/{skill_name}")

    mcp_config = data.get("mcp")
    if mcp_config:
        resolved = resolve_secrets(mcp_config, env)
        mcp_path = _config.CLAUDE_DIR / "mcp.json"
        with open(mcp_path, "w") as f:
            json.dump({"mcpServers": resolved}, f, indent=2)
        managed.append("mcp.json")

    return managed


def cmd_init() -> None:
    """Bootstrap ~/.ccenv/ with example profile files and an initial state.json."""
    _config.CCENV_DIR.mkdir(exist_ok=True)
    _config.PROFILES_DIR.mkdir(exist_ok=True)

    gitignore = _config.CCENV_DIR / ".gitignore"
    if not gitignore.exists():
        gitignore.write_text(".env\n")

    env_example = _config.CCENV_DIR / ".env.example"
    if not env_example.exists():
        env_example.write_text(
            "# Copy this file to .env and fill in your secrets\n"
            "# JENKINS_TOKEN=your-token-here\n"
        )

    example_md = _config.PROFILES_DIR / "example-claude.md"
    if not example_md.exists():
        example_md.write_text(
            "# Example Claude Instructions\n\n"
            "This is a starter instruction file for the 'example' profile.\n"
        )

    example_skill = _config.PROFILES_DIR / "example-skill"
    if not example_skill.exists():
        example_skill.mkdir()
        (example_skill / "SKILL.md").write_text(
            "# Example Skill\n\nDescribe this skill here.\n"
        )

    example_yaml = _config.PROFILES_DIR / "example.yaml"
    if not example_yaml.exists():
        example_yaml.write_text(
            "instructions: example-claude.md\n"
            "skills:\n"
            "  - example-skill\n"
            "# mcp:\n"
            "#   my-server:\n"
            '#     command: "npx my-mcp-server"\n'
            "#     env:\n"
            '#       MY_TOKEN: "${MY_TOKEN}"\n'
        )

    if not _config.STATE_FILE.exists():
        write_state({"active_profile": None, "managed_paths": []})

    print(f"Initialized ccenv at {_config.CCENV_DIR}")
    print(f"Example profile: {_config.PROFILES_DIR}/example.yaml")
    print("Run: ccenv apply example")


def cmd_apply(profile_name: str) -> None:
    """Apply a profile to ~/.claude/ and record managed paths in state.json."""
    managed = apply_profile(profile_name)
    state = read_state()
    state["active_profile"] = profile_name
    state["managed_paths"] = managed
    write_state(state)
    print(f"Applied profile '{profile_name}'")
    for p in managed:
        print(f"  ~/.claude/{p}")


def cmd_switch(profile_name: str) -> None:
    """Remove previously managed paths then apply the new profile atomically."""
    state = read_state()
    old_managed = state.get("managed_paths") or []
    if old_managed:
        delete_managed_paths(old_managed)
    managed = apply_profile(profile_name)
    state["active_profile"] = profile_name
    state["managed_paths"] = managed
    write_state(state)
    print(f"Switched to profile '{profile_name}'")
    for p in managed:
        print(f"  ~/.claude/{p}")


def cmd_status() -> None:
    """Print the active profile and its managed ~/.claude/ paths from state.json."""
    state = read_state()
    active = state.get("active_profile")
    if active is None:
        print("No profile active")
        return
    print(f"Active profile: {active}")
    managed = state.get("managed_paths") or []
    if managed:
        print("Managed paths:")
        for p in managed:
            print(f"  ~/.claude/{p}")
