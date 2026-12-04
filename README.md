# ccenv

A small CLI that manages `~/.claude/` as a versioned, switchable configuration driven by YAML profiles.

## Install

```bash
pip install .
```

## Quick start

```bash
ccenv init             # creates ~/.ccenv/ and an example profile
ccenv apply example    # applies the example profile to ~/.claude/
ccenv status           # show the active profile
ccenv switch <name>    # switch to a different profile
```

## Profile format

Create `~/.ccenv/profiles/<name>.yaml`:

```yaml
instructions: my-claude.md      # markdown file, relative to ~/.ccenv/profiles/
skills:
  - my-skill                    # skill directory, relative to ~/.ccenv/profiles/
mcp:
  my-server:
    command: "npx my-mcp-server"
    env:
      MY_TOKEN: "${MY_TOKEN}"   # resolved from ~/.ccenv/.env or the environment
```

Put secrets in `~/.ccenv/.env` (gitignored):

```
MY_TOKEN=your-actual-token
```

## How it works

`apply`/`switch` creates symlinks from `~/.claude/CLAUDE.md` and
`~/.claude/skills/<name>` into your profile directory, and writes
`~/.claude/mcp.json` directly with secrets resolved. `switch` removes only the
paths it previously created (tracked in `~/.ccenv/state.json`) before writing
the new profile — it never does a blanket wipe, so manually-added files in
`~/.claude/` are left alone.

## Running tests

```bash
pip install pytest
pytest
```
