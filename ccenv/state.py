import json
import ccenv.config as _config


def read_state() -> dict:
    if not _config.STATE_FILE.exists():
        return {"active_profile": None, "managed_paths": []}
    with open(_config.STATE_FILE) as f:
        return json.load(f)


def write_state(state: dict) -> None:
    _config.STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(_config.STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)
