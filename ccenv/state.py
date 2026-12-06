"""Read and write ~/.ccenv/state.json (active profile + managed paths)."""
import json
import ccenv.config as _config


def read_state() -> dict:
    """Return current state, defaulting to no active profile if the file is absent."""
    if not _config.STATE_FILE.exists():
        return {"active_profile": None, "managed_paths": []}
    with open(_config.STATE_FILE) as f:
        return json.load(f)


def write_state(state: dict) -> None:
    """Persist state to disk, creating parent directories as needed."""
    _config.STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(_config.STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)
