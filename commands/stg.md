---
description: Operate the STG (Semantic Tension Graph) — persistent associative memory for AI agents. Auto-installs stg-engine into ~/.stg/venv on first use.
argument-hint: <command> [args...]
---

# /scos:stg — Semantic Tension Graph

> **What STG is:** a persistent knowledge graph (`.stg` SQLite file) you ingest into and recall from associatively. Memory survives across Claude Code sessions. ~3 ms load, microsecond queries.
> **What this skill does:** invokes `stg <subcommand>` from a private venv (`~/.stg/venv/`), auto-installs on first use, no global PATH pollution.

---

## 0. Argument parsing

```
ARGUMENTS: $ARGUMENTS
```

**Decision tree:**

| `$ARGUMENTS` | Action |
|---|---|
| empty or `help` | Run `<STG> guide` (the full 846-line guide bundled in stg-engine) and stop |
| starts with `stats` / `propagate` / `ingest` / `query` / etc. | Run Bootstrap (§1) if not already cached, then `<STG> <subcommand>` |
| unrecognized | Show "did you mean…" suggestion + `<STG> --help` |

---

## 1. Bootstrap — run ONCE per session, then cache `<STG>` path

Skills run inside Claude Code's Bash tool which works on macOS, Linux, and Windows (via Git Bash or PowerShell). Use the Python one-liner below — Python is the only thing all three platforms agree on for path semantics.

### 1a. Detect existing install

Locate a Python launcher. `python3` is standard on macOS/Linux. Windows installs from winget usually only ship `python` (no `python3` alias); installs from python.org also ship the `py` launcher.

```bash
PY=$(command -v python3 2>/dev/null || command -v python 2>/dev/null || command -v py 2>/dev/null) || {
  echo "ERROR: Python 3.10+ not found on PATH. Install it before continuing."
  exit 1
}

"$PY" -c "
import os, sys
venv = os.path.expanduser('~/.stg/venv')
sub = 'Scripts' if sys.platform == 'win32' else 'bin'
exe = 'stg.exe' if sys.platform == 'win32' else 'stg'
stg = os.path.join(venv, sub, exe)
print(stg if os.path.exists(stg) else 'NOT_INSTALLED')
"
```

- **Returns absolute path → CACHE THIS as `<STG>` for the rest of the conversation. Skip §1b. Then go to §1d (Windows only).**
- Returns `NOT_INSTALLED` → proceed to §1b.

### 1b. Install (only if §1a returned `NOT_INSTALLED`)

Tell the user:

> STG isn't installed yet on this machine. I'll create a private virtualenv at `~/.stg/venv/` and `pip install stg-engine` (~5 MB, takes ~10 seconds). Nothing outside `~/.stg/` will be touched. OK?

Wait for confirmation. Then (using `$PY` from §1a):

```bash
# Create venv — Python's venv module is cross-platform
"$PY" -m venv ~/.stg/venv

# Install stg-engine into the venv.
# Use `python -m pip` (NOT direct pip / pip.exe): on Windows, pip.exe cannot
# self-upgrade in-place because it's the running executable. python -m pip
# works on every platform.
if [ -x ~/.stg/venv/Scripts/python.exe ]; then
  # Windows
  ~/.stg/venv/Scripts/python.exe -m pip install -U pip stg-engine
else
  # macOS / Linux
  ~/.stg/venv/bin/python -m pip install -U pip stg-engine
fi
```

Re-run §1a to get the absolute path → cache as `<STG>`.

### 1c. (Optional) Pick an agent name

stg-engine isolates memory per "agent" under `~/.stg/<agent-name>/memory.stg`. Default is `default`. If the user wants a custom name (recommended for clarity):

```bash
<STG> config set default-agent <name>     # e.g. "alice", "research", "work"
```

### 1d. Windows console encoding (Windows only — run once per session)

The default Windows console codepage (GBK / cp1252) cannot encode the unicode characters that stg-engine emits (⛔ ✓ → etc.), causing `UnicodeEncodeError: 'gbk' codec can't encode character`. Force UTF-8 for the shell session:

```bash
export PYTHONIOENCODING=utf-8
```

Run this once per session before any `<STG>` call. macOS and Linux don't need it.

---

## 2. Calling convention

After Bootstrap, **every command in this session uses the cached `<STG>` absolute path**. Example:

```bash
<STG> stats
<STG> propagate "linux scheduler"
<STG> ingest '[A] -> [B] ::mod(confidence=0.9, description="...")'
```

This is **mode A — zero environment modification**. No PATH change, no shell rc edits, no aliases. Cleanly reversible (`rm -rf ~/.stg/venv` removes everything except the user's `.stg` data files).

### Modes B and C — opt-in convenience for power users

If the user explicitly says they want to type `stg` directly in their own terminal (not just have Claude run it), offer one of these. **Do not modify dotfiles without explicit permission.**

| Mode | macOS / Linux | Windows |
|------|--------------|---------|
| **B. PATH** | append `export PATH="$HOME/.stg/venv/bin:$PATH"` to `~/.zshrc` or `~/.bashrc` | `setx PATH "%PATH%;%USERPROFILE%\.stg\venv\Scripts"` |
| **C. Alias / function** | `alias stg='~/.stg/venv/bin/stg'` in `~/.zshrc` | PowerShell function in `$PROFILE` |

Mode A remains the default for skill invocations regardless — modes B/C only affect the user's own terminal experience.

---

## 3. Quick command reference

The full reference is `<STG> guide` (846 lines bundled with stg-engine). The most-used commands:

### Essential

| Command | Purpose |
|---|---|
| `<STG> stats` | Graph overview (nodes, edges, Ψ quality metric) |
| `<STG> propagate "<text>"` | Associative recall — finds related nodes via spreading activation. Auto-runs Hebbian learning. |
| `<STG> ingest '<STL>'` | Store one edge (see §4 for STL syntax) |
| `<STG> ingest-file <path>` | Bulk ingest from a `.md` / `.txt` / `.stl` file |
| `<STG> feedback session-end` | Cleanup at end of session — **always run this before closing** |

### Retrieval

| Command | Purpose |
|---|---|
| `<STG> query <pattern>` | Substring search of node names |
| `<STG> grep <pattern>` | Regex search of descriptions and lessons |
| `<STG> node <name>` | Full detail of one node + all its edges |
| `<STG> paths <src> <tgt>` | Find chains between two nodes |
| `<STG> dump` | Paginated browse of the whole graph |

### Knowledge management

| Command | Purpose |
|---|---|
| `<STG> tensions [active\|resolved]` | View contradictions in the graph |
| `<STG> learn path <n1> <n2> [<n3>...]` | Strengthen a known-good reasoning path |
| `<STG> prune [--dry-run]` | Remove low-salience unused edges |
| `<STG> backup [--keep N]` | Backup `.stg` file (auto-rotated) |

### Temporal / advanced

`<STG> temporal range/around/build/replay`, `<STG> topology`, `<STG> cognitive`, `<STG> telemetry`, `<STG> use <skill>`. **Don't memorize these — point the user to `<STG> guide` when relevant.**

---

## 4. STL ingest syntax (minimum quality bar)

```
[Source] -> [Target] ::mod(key=value, key=value, ...)
```

**Required modifiers (refuse to ingest without these):**

| Field | Why |
|---|---|
| `confidence=0-1` | How sure are we this is true? |
| `description="..."` | One-line semantic content. Empty descriptions = junk edges. |

**Strongly recommended — pick at least one Meta Semantic Field:**

| Field | Use when |
|---|---|
| `is_a="..."` | Classification / type ("X is a kind of Y") |
| `action="..."` | Behavior / causation (X triggers / modifies / produces Y) |
| `role="..."` | Functional role (X serves as Y) |
| `status="..."` | State (deprecated / active / leader) |

**Confidence calibration:**

| Range | Use for |
|---|---|
| 0.95-1.0 | Definitions, math, direct quotes |
| 0.85-0.94 | Strong evidence facts |
| 0.70-0.84 | General knowledge |
| 0.50-0.69 | Possible but uncertain |
| < 0.50 | Speculative |

**Three patterns for what to put on an edge:**

| Pattern | When | Example |
|---|---|---|
| **Pointer** | Content > 2-3 sentences | `path="docs/spec.md"` + 1-line description |
| **Event** | One-line lesson or fact | `lesson="..."` directly on edge |
| **Skill** | Executable script | `executable="true"` + `interpreter` + `args_template` (see `<STG> guide` for safety opt-in) |

---

## 5. After-ingest checklist

After every `<STG> ingest`:

1. **Did stg suggest candidate communities?** (e.g. "candidates: 1. PhysicsHub  2. CausalChain")
   → If the new node fits one or more, run `<STG> bind 1,2` to attach. Otherwise the node is an isolated leaf.
2. **Did stg flag a supersede conflict?** (same source + same field+value, different target)
   → That's a correction signal — investigate before ingesting again.

---

## 6. End-of-session

**Always before the conversation ends:**

```bash
<STG> feedback session-end
```

Prunes weakened edges, flushes telemetry, clears active context. Skipping this leaks ephemeral state into the next session.

---

## 7. Where to learn more

| Source | Content |
|---|---|
| `<STG> guide` | Full 846-line bundled guide |
| `<STG> --help` | Per-command flags |
| https://github.com/scos-lab/stg-skill-plugin | This plugin |
| https://stl-lang.org | STL language and STG project home |
