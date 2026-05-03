# SCOS for Claude Code

Adds a `/scos:stg` slash command to **Claude Code** that operates a **Semantic Tension Graph** — persistent associative memory for AI agents.

On first use, this plugin auto-installs the [`stg-engine`](https://pypi.org/project/stg-engine/) PyPI package into a private virtualenv at `~/.stg/venv/`. Nothing outside `~/.stg/` is touched. No PATH modifications. No dotfile edits. Cleanly removable.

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

## Underlying engine

This plugin is a thin Claude Code wrapper over [`stg-engine`](https://pypi.org/project/stg-engine/), a standalone Python package usable from any other Python project, MCP server, or CLI shell.

- **PyPI:** https://pypi.org/project/stg-engine/
- **Project home:** https://stl-lang.org

---

## License

**This plugin (the slash-command skill, manifest, and docs): Apache License 2.0** — free for any use including commercial. See [LICENSE](LICENSE).

The underlying `stg-engine` Python package is licensed separately under **BUSL-1.1** (free for non-commercial use; commercial license required for businesses — see https://stl-lang.org). The plugin merely installs and invokes it; using the plugin in a commercial setting requires the appropriate stg-engine commercial license.
