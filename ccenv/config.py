"""Canonical path constants shared across all ccenv modules."""
from pathlib import Path

CCENV_DIR = Path.home() / ".ccenv"
PROFILES_DIR = CCENV_DIR / "profiles"
STATE_FILE = CCENV_DIR / "state.json"
ENV_FILE = CCENV_DIR / ".env"
CLAUDE_DIR = Path.home() / ".claude"
