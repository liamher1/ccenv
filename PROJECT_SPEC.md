# Project: ccenv - Claude Code Environment Manager

## Context
Claude Code reads its configuration from `~/.claude/`, which contains exactly
three things:
```
~/.claude/
├── CLAUDE.md       # one instruction file
├── skills/         # a folder of skill subfolders (each a directory with a SKILL.md)
│   ├── skill-a/
│   └── skill-b/
└── mcp.json        # one JSON file listing MCP servers
```

Different roles want different setups (a DevOps engineer wants Terraform/Jenkins
tooling, a frontend developer wants React conventions/Figma). Today people set
this up by hand with no good way to switch between setups or share them.

## Goal
Build a small CLI tool, `ccenv`, that manages `~/.claude/` as a versioned,
switchable configuration driven by "profiles" the user declares.

## Target platform
- OS: Linux (or macOS — pick one)
- Language: Python 3.11+
- CLI framework: argparse (or click, your choice) — keep it simple

## Commands required (minimum)
1. `ccenv init` — set up the tool's own working directory and an example profile.
2. `ccenv apply <profile>` — read the declaration for a profile and make
   `~/.claude/` match it exactly.
3. `ccenv switch <profile>` — change the active profile, cleanly removing
   everything the previous profile left behind before writing the new one.
4. `ccenv status` — show which profile is currently active.

## Design decisions (locked — do not re-litigate)

### Declaration format: YAML
One file per profile, stored at `~/.ccenv/profiles/<name>.yaml`.
Chosen for human-editing readability (comments, no bracket noise) — matches
the format users already expect from docker-compose / GitHub Actions.
Tradeoff accepted: requires the `PyYAML` dependency, and YAML is
indentation-sensitive (a single stray space breaks or silently changes
structure) — mitigated by parsing with `yaml.safe_load` (never `yaml.load`)
and giving clear parse-error messages, not raw stack traces.

### File placement strategy: symlink (with one exception)
- `CLAUDE.md` and every `skills/<name>/` folder are created as **symlinks**
  pointing into `~/.ccenv/profiles/<profile>/...`.
  Reasoning: makes `switch` atomic and cheap (unlink + re-link, no byte
  copying), and makes the on-disk state transparent for the demo
  (`ls -la ~/.claude/` shows exactly where each file comes from via the `->`
  arrow).
- `mcp.json` is the **exception**: it is written directly (not symlinked),
  because its content depends on a secret resolved at apply/switch time —
  you cannot symlink to a value that doesn't exist as a static file.

### Tool's own working directory: `~/.ccenv/`
Kept fully separate from `~/.claude/`, which is treated as a disposable,
fully-managed output directory — never a place to store the tool's own
bookkeeping.

```
~/.ccenv/
├── profiles/
│   ├── devops.yaml
│   └── frontend.yaml
├── state.json
└── .env            # gitignored
```

### State tracking: `~/.ccenv/state.json`
Holds:
```json
{
  "active_profile": "devops",
  "managed_paths": ["CLAUDE.md", "skills/terraform-helper", "skills/jenkins-trigger", "mcp.json"]
}
```
`managed_paths` is the exact, explicit list of paths under `~/.claude/` that
the last `apply`/`switch` created. `switch` deletes ONLY these paths before
writing the new profile's content — it never does a blanket wipe of
`~/.claude/skills/`, to avoid deleting content the user added manually.

### Safe deletion logic (critical correctness point)
For each path in `managed_paths`, deletion must check in this exact order:
```python
if path.is_symlink():
    path.unlink()          # removes only the link, never follows it
elif path.is_dir():
    shutil.rmtree(path)    # only for a real (non-symlink) directory
else:
    path.unlink()          # regular file, e.g. mcp.json
```
`is_symlink()` MUST be checked first: a symlink pointing at a directory also
returns `True` from `is_dir()`, so checking `is_dir()` first would route a
symlink into `shutil.rmtree`, which follows the link and destroys the
original profile content in `~/.ccenv/profiles/`. Given our symlink-first
strategy, the `elif path.is_dir()` branch is a defensive fallback (it won't
normally trigger in the happy path), not the common case.

### Secrets: `~/.ccenv/.env` (gitignored)
Never written into the versioned profile YAML files. Profile files reference
secrets by variable name only (e.g. `${JENKINS_TOKEN}`); the tool resolves
them from the environment at apply/switch time. `.env` is excluded via
`.gitignore` from the start (before the first commit) to avoid ever
committing a real token; a `.env.example` with placeholder values ships
alongside it for new users.

## Example profile schema
```yaml
instructions: devops-claude.md       # relative path to a markdown file
skills:
  - terraform-helper                  # relative path to a skill folder
  - jenkins-trigger
mcp:
  jenkins:
    command: "npx jenkins-mcp-server"
    env:
      JENKINS_TOKEN: "${JENKINS_TOKEN}"   # resolved from ~/.ccenv/.env
```

## Non-goals (explicitly out of scope)
- Not modifying or building Claude Code itself.
- No GUI, web service, or registry.
- No multi-OS support.
- Real MCP servers/skills not required — fake/stub content is fine.

## Quality bar
- Code should be readable by a teammate — not necessarily perfect.
- Tests required (unit tests for apply/switch state transitions at minimum,
  including a test that a symlinked directory is never routed through
  `shutil.rmtree`).
- A GitHub Actions workflow that runs tests (including `pip install
  PyYAML` or equivalent) on every push.
- README that gets a new user running in under 5 minutes.
