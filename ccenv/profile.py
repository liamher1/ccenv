"""Load YAML profiles and resolve ${VAR} secret references from env / .env file."""
import os
import re
import yaml
import ccenv.config as _config


def load_env_file() -> dict:
    """Parse ~/.ccenv/.env into a key→value dict; returns empty dict if absent."""
    env: dict = {}
    if not _config.ENV_FILE.exists():
        return env
    with open(_config.ENV_FILE) as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                env[key.strip()] = value.strip()
    return env


def _resolve_str(value: str, env: dict) -> str:
    """Replace every ${VAR} in value with its resolved secret; raises ValueError if missing."""
    def replacer(match: re.Match) -> str:
        var_name = match.group(1)
        resolved = env.get(var_name) or os.environ.get(var_name)
        if resolved is None:
            raise ValueError(
                f"Secret '{var_name}' not found in environment or .env file"
            )
        return resolved

    return re.sub(r"\$\{([^}]+)\}", replacer, value)


def resolve_secrets(obj: object, env: dict) -> object:
    """Recursively expand ${VAR} placeholders in any str/dict/list structure."""
    if isinstance(obj, str):
        return _resolve_str(obj, env)
    if isinstance(obj, dict):
        return {k: resolve_secrets(v, env) for k, v in obj.items()}
    if isinstance(obj, list):
        return [resolve_secrets(v, env) for v in obj]
    return obj


def load_profile(name: str) -> dict:
    """Load and parse a profile YAML by name; raises FileNotFoundError / ValueError on failure."""
    profile_file = _config.PROFILES_DIR / f"{name}.yaml"
    if not profile_file.exists():
        raise FileNotFoundError(f"Profile '{name}' not found at {profile_file}")
    with open(profile_file) as f:
        try:
            data = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise ValueError(f"Failed to parse profile '{name}': {e}")
    return data or {}
