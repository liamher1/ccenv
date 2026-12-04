# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

`ccenv` — a Python 3.11+ CLI tool that manages `~/.claude/` as a versioned, switchable configuration driven by YAML "profiles". Full spec is in `PROJECT_SPEC.md`.

## Commands

```bash
# Install in editable mode (once virtualenv is active)
pip install -e .

# Run the CLI
ccenv init
ccenv apply <profile>
ccenv switch <profile>
ccenv status

# Run tests
pytest

# Run a single test
pytest tests/test_switch.py::test_symlink_dir_not_rmtree -v
```

## Architecture

**Working directory layout:**
```
~/.ccenv/
├── profiles/<name>.yaml   # one file per profile
├── state.json             # tracks active_profile + managed_paths
└── .env                   # gitignored; holds secrets
```

**Output directory** (`~/.claude/`) is fully managed — treated as disposable output, never used for tool bookkeeping.

**apply/switch flow:**
1. Load profile YAML with `yaml.safe_load` (never `yaml.load`)
2. Resolve `${VAR}` secret references from env / `~/.ccenv/.env`
3. Delete only the paths listed in `state.json["managed_paths"]` (not a blanket wipe)
4. Symlink `CLAUDE.md` and each `skills/<name>/` folder into `~/.ccenv/profiles/<profile>/...`
5. Write `mcp.json` directly (not a symlink — content depends on resolved secrets)
6. Update `state.json`

**Critical deletion order** (see `PROJECT_SPEC.md` §"Safe deletion logic"):
```python
if path.is_symlink():   # MUST be first — symlink-to-dir is_dir() too
    path.unlink()
elif path.is_dir():
    shutil.rmtree(path)
else:
    path.unlink()
```

## Key design decisions (locked)

- **YAML** for profile declarations (`PyYAML` dependency, `safe_load` only)
- **Symlinks** for `CLAUDE.md` and skill folders; **direct write** for `mcp.json`
- **`managed_paths`** in `state.json` — `switch` removes exactly these, never more
- Secrets stay out of YAML; profile files reference them as `${VAR_NAME}`
- Target platform: Linux/macOS (no Windows support required)

## Tests required

- Unit tests for `apply` and `switch` state transitions
- A test asserting a symlinked directory is never routed through `shutil.rmtree`
- GitHub Actions workflow running tests on every push (install `PyYAML`, run `pytest`)
