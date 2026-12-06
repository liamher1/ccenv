# How ccenv works

A code-level walkthrough for contributors reading this for the first time.

## Module map

| File | Responsibility |
|------|----------------|
| `ccenv/config.py` | Path constants (`~/.ccenv/`, `~/.claude/`, etc.) — imported everywhere |
| `ccenv/state.py` | Read/write `~/.ccenv/state.json` |
| `ccenv/profile.py` | Load a profile YAML; resolve `${VAR}` secrets |
| `ccenv/ops.py` | Core logic: `apply_profile`, `cmd_*` functions |
| `ccenv/cli.py` | `argparse` wiring; calls into `ops` |
| `ccenv/__main__.py` | Enables `python -m ccenv` |

## Data flow: `ccenv apply <name>`

```
argv
 └─ cli.main()
     └─ cmd_apply(name)               # ops.py
         ├─ apply_profile(name)
         │   ├─ load_profile(name)    # profile.py — reads ~/.ccenv/profiles/<name>.yaml
         │   ├─ load_env_file()       # profile.py — reads ~/.ccenv/.env
         │   ├─ resolve_secrets(mcp)  # profile.py — expands ${VAR} in mcp block
         │   ├─ symlink CLAUDE.md     → ~/.claude/CLAUDE.md
         │   ├─ symlink each skill    → ~/.claude/skills/<name>
         │   └─ write mcp.json        → ~/.claude/mcp.json  (direct write, not symlink)
         └─ write_state(...)          # state.py — saves active_profile + managed_paths
```

`ccenv switch` does the same thing but first calls `delete_managed_paths` to remove
whatever the previous `apply` left behind, using the list stored in `state.json`.

## Why symlinks for CLAUDE.md and skills, but not mcp.json

Symlinks make `switch` cheap and transparent — `ls -la ~/.claude/` shows exactly
where each file comes from. `mcp.json` cannot be a symlink because its content
contains resolved secrets that only exist as a runtime value, not as a static file
in `~/.ccenv/profiles/`.

## The safe-delete ordering (critical)

```python
if path.is_symlink():   # checked FIRST
    path.unlink()
elif path.is_dir():
    shutil.rmtree(path)
else:
    path.unlink()
```

A symlink pointing at a directory also returns `True` from `is_dir()`. If `is_dir()`
were checked first, `shutil.rmtree` would follow the link and destroy the original
profile content in `~/.ccenv/profiles/`. The `is_symlink()` guard prevents this.

## State file

`~/.ccenv/state.json` holds exactly two fields:

```json
{
  "active_profile": "devops",
  "managed_paths": ["CLAUDE.md", "skills/terraform-helper", "mcp.json"]
}
```

`switch` deletes only these paths — never a blanket wipe — so any files the user
added manually to `~/.claude/` are left untouched.

## Secret resolution

Profile YAMLs reference secrets as `${VAR_NAME}`. At apply/switch time,
`resolve_secrets` walks the parsed YAML tree and replaces every placeholder by
looking first in `~/.ccenv/.env`, then in the process environment. The `.env` file
is gitignored from the start so tokens are never committed.
