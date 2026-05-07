# SCOS for Claude Code

Adds two slash commands and one event hook to **Claude Code**:

- `/scos:stg` — operate a **Semantic Tension Graph** (persistent associative memory for AI agents)
- `/scos:learn` — write a permanent STL/STG awareness block into the host agent's memory file (CLAUDE.md / GEMINI.md / AGENTS.md), so any agent immediately knows it has STG memory available
- **PreCompact hook** — fires when Claude Code's built-in `/compact` runs: persists the STG (telemetry flush, salience decay, prune, save) and rewrites the compaction prompt to produce structured STL edges instead of free-form prose

On first use of `/scos:stg`, this plugin auto-installs the [`stg-engine`](https://pypi.org/project/stg-engine/) PyPI package into a private virtualenv at `~/.stg/venv/`. Nothing outside `~/.stg/` is touched. No PATH modifications. No dotfile edits. Cleanly removable.

---

## What is STG?

A knowledge graph that persists on disk as a `.stg` SQLite file. You ingest facts as **edges** with a tiny grammar:

```
[Source] -> [Target] ::mod(confidence=0.9, description="...", action="triggers")
```

Then recall associatively:

```
/scos:stg propagate "linux scheduler"
```

stg-engine spreads activation through the graph (Hebbian learning, gravitational propagation, supersede detection, temporal reasoning) and returns the most relevant nodes — rebuilding the cognitive context for whatever you're working on. ~3 ms load, microsecond queries.

This is **persistent memory for AI agents** — what it remembers about your project survives across sessions, machines, and Claude Code restarts.

---

## Install

```
/plugin marketplace add scos-lab/stg-skill-plugin
/plugin install scos@scos-lab
```

Then in any Claude Code session:

```
/scos:stg stats
```

The first call triggers a one-time bootstrap — Claude will ask permission, then create `~/.stg/venv/` and `pip install stg-engine` (~5 MB, ~10 seconds).

**Requirements:** Python 3.10 or newer must be installed on your system. Works on macOS, Linux, and Windows.

---

## Common commands

```
/scos:stg stats                              # graph overview
/scos:stg propagate "<topic>"                # associative recall
/scos:stg ingest '[A] -> [B] ::mod(...)'     # store knowledge
/scos:stg query <pattern>                    # search node names
/scos:stg node <name>                        # full node detail
/scos:stg paths <src> <tgt>                  # find chains between nodes
/scos:stg guide                              # full 846-line bundled guide
/scos:stg feedback session-end               # cleanup at end of session (always run this)
```

The full command catalog (~70 commands) is shown by `/scos:stg guide`.

---

## /scos:learn — onboard any agent in one command

```
/scos:learn                # write awareness block to detected memory file
/scos:learn --show         # preview the content + target path, don't write
/scos:learn --remove       # cleanly remove a previously injected block
/scos:learn --force <path> # write to a custom memory file path
```

`/scos:learn` solves a real problem: installing `/scos:stg` gives an agent the *tool* but doesn't tell the agent it has STG memory available. A fresh session might never invoke it. `/scos:learn` writes a ~2 KB awareness block — STL syntax, edge usage modes, common moments to reach for STG, command catalog — directly into the agent's memory file (e.g. `~/.claude/CLAUDE.md`). The block persists across sessions, machines, and Claude Code restarts.

**When to run it:**

| Situation | Command |
|---|---|
| Just installed `scos@scos-lab` for the first time | `/scos:learn` |
| New machine (fresh `~/.claude/CLAUDE.md`) | `/scos:learn` |
| Switched host agent (Claude Code → Gemini CLI → Codex) | `/scos:learn` |
| Preview content + target path without writing | `/scos:learn --show` |
| Remove the block (clean uninstall) | `/scos:learn --remove` |
| Memory file is in a non-standard location | `/scos:learn --force <path>` |

You don't need to run this repeatedly — it's idempotent. The only reason to re-run is when the protocol version bumps (`v1` → `v2`) and you want the new content; the skill detects the older marker and upgrades in place.

**Detection order:** `~/.claude/CLAUDE.md` → `~/.gemini/GEMINI.md` → `~/.codex/AGENTS.md` → `~/AGENTS.md` → prompt for path.

**Idempotent:** versioned marker (`<!-- scos-learn-v1:start --> ... <!-- scos-learn-v1:end -->`). Re-running replaces in place. Never duplicates.

**Cross-agent:** runs unchanged on Claude Code, Gemini CLI, Codex, Aider, and any other host that uses one of the standard memory file names.

**Project-level safety:** writes only to *user-level* memory files. Project-level `CLAUDE.md` is git-tracked and is never modified — auto-content there would pollute team commits.

---

## PreCompact hook — turn /compact output into STG edges

Claude Code's built-in `/compact` summarizes the session as free-form text. That summary is OK for skim-reading but useless as input to a knowledge graph: no anchors, no edges, no confidence calibration. This plugin installs a PreCompact hook that does two things every time `/compact` runs:

1. **Runs `stg feedback session-end`** — flushes telemetry, creates Hebbian co-activation edges from the session's propagation traces, decays salience, prunes weak edges, and persists the `.stg` file. So the work the agent did *during* this session is captured in the graph before the conversation context evaporates.

2. **Injects the canonical STL compaction protocol** into the compact prompt — the model is told to extract the session as STL edges with required `confidence`, mandatory meta semantic field (`is_a` / `action` / `role` / `status` / `phase`), and an `stg_candidate=true` flag on edges worth persisting. The output of `/compact` becomes paste-ready into `/scos:stg ingest`.

**Zero configuration.** The hook is registered via the plugin's `hooks/hooks.json` and fires automatically. Always exits 0 (never blocks compaction). Graceful no-op if `~/.stg/venv/` hasn't been bootstrapped yet — protocol still injects so the model uses STL format, but session-end is skipped with a notice on stderr.

**Customization.** The protocol text lives in [`content/compact-protocol-v1.md`](content/compact-protocol-v1.md). To override locally, fork the repo and edit that file — it's loaded verbatim at compact time. Future protocol revisions bump to `v2`, `v3`, etc.

**Hook spec:** [`hooks/hooks.json`](hooks/hooks.json) registers `python3 ${CLAUDE_PLUGIN_ROOT}/hooks/precompact-stg-session-end.py` on the `PreCompact` event with a 35-second timeout (25s for session-end + headroom for protocol injection).

---

## Where your data lives

```
~/.stg/
├── venv/                    # the isolated Python install (this plugin's only sandbox)
├── config.json              # cross-agent settings
└── <agent-name>/            # per-agent isolated memory
    ├── memory.stg           # the SQLite knowledge graph
    └── stg_settings.json    # per-agent config
```

Default agent name is `default`. Change it with `/scos:stg config set default-agent <name>`.

To completely uninstall:

```
/plugin uninstall scos@scos-lab
rm -rf ~/.stg/         # remove all data and the venv
```

---

## Design choices

- **Default invocation: absolute path inside the venv.** Claude calls `~/.stg/venv/bin/stg` (or `~/.stg/venv/Scripts/stg.exe` on Windows) directly. No PATH change required.
- **Optional convenience modes.** If you want to type `stg ...` in your own terminal, the skill can offer to add the venv to your PATH or set up a shell alias — but never modifies dotfiles without your permission.
- **Cross-platform via Python's `venv` module.** Same install command on macOS, Linux, Windows.
- **Multi-agent native.** stg-engine has built-in agent isolation; one Claude Code install can switch between research / work / personal memory graphs.

---

## Troubleshooting

### Windows: `python3` not found

Standard winget Python install (`OpenJS.NodeJS.LTS` / `Python.Python.3.12`) only registers `python`, not `python3`. Since v0.1.1 the bootstrap probes `python3 → python → py` automatically. If you're still on v0.1.0, upgrade with `/plugin update scos@scos-lab`.

### Windows: `UnicodeEncodeError: 'gbk' codec can't encode character`

The Windows console codepage on Chinese-locale (GBK) and many European-locale (cp1252) systems can't encode the unicode characters stg-engine emits. Set UTF-8 once per shell session:

```bash
export PYTHONIOENCODING=utf-8
```

Since v0.1.1 the bootstrap mentions this in §1d. The fix is set-and-forget within a session.

### Windows: `pip install -U pip` fails with exit 1

Direct `pip.exe install -U pip` cannot self-upgrade in-place on Windows (pip.exe is the running executable). Use `python -m pip` form:

```bash
~/.stg/venv/Scripts/python.exe -m pip install -U pip stg-engine
```

Since v0.1.1 the bootstrap uses this form by default.

---

## Underlying engine

This plugin is a thin Claude Code wrapper over [`stg-engine`](https://pypi.org/project/stg-engine/), a standalone Python package usable from any other Python project, MCP server, or CLI shell.

- **PyPI:** https://pypi.org/project/stg-engine/
- **Project home:** https://stl-lang.org

---

## License

**This plugin (the slash-command skill, manifest, and docs): Apache License 2.0** — free for any use including commercial. See [LICENSE](LICENSE).

The underlying `stg-engine` Python package is licensed separately under **BUSL-1.1** (free for non-commercial use; commercial license required for businesses — see https://stl-lang.org). The plugin merely installs and invokes it; using the plugin in a commercial setting requires the appropriate stg-engine commercial license.
