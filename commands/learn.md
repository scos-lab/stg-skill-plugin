---
description: Teach this agent what STL/STG are and write a permanent awareness block into its memory file (CLAUDE.md / GEMINI.md / AGENTS.md). Idempotent — safe to re-run.
argument-hint: [--show | --remove | --force]
allowed-tools: Read, Edit, Write, Bash, Glob
---

# /scos:learn — Onboard this agent to STL/STG

> **What this does:** Injects a ~2 KB awareness block into the host agent's memory file so the agent permanently knows what STL/STG are and when to reach for `/scos:stg`. Pairs with the `/scos:stg` skill (which provides the *tool*; this provides the *understanding*).
> **Why it exists:** Installing `/scos:stg` gives an agent access to STG memory but doesn't tell the agent it has STG memory available. A fresh session might never invoke it. This skill closes that gap with one command.
> **Idempotency:** Safe to re-run. Detects the existing marker block and replaces in place. Never duplicates.

---

## When to run this

| Situation | Command |
|---|---|
| Just installed `scos@scos-lab` for the first time | `/scos:learn` |
| Switched to a new machine (fresh `~/.claude/CLAUDE.md`) | `/scos:learn` |
| Switched host agent (e.g. Claude Code → Gemini CLI → Codex) | `/scos:learn` |
| Want to preview the content + target path before writing | `/scos:learn --show` |
| Want to remove the awareness block (clean uninstall) | `/scos:learn --remove` |
| Memory file lives somewhere non-standard | `/scos:learn --force <path>` |
| Already see the marker block in your memory file | skip — re-running is harmless but unnecessary |

**You don't need to run this repeatedly.** The skill is fully idempotent — running it ten times gives the same result as once. The only reason to deliberately re-run is when the protocol version bumps (`v1` → `v2`) and you want the new content. The skill detects older markers and upgrades in place; you'll never end up with two blocks.

**One agent ≠ one machine.** The block lives in the host agent's user-level memory file (`~/.claude/CLAUDE.md`, `~/.gemini/GEMINI.md`, etc.), so each new (machine × agent) pair needs one run. Two Claude Code installs on the same laptop share `~/.claude/CLAUDE.md` — one run covers both.

---

## 0. Argument parsing

```
ARGUMENTS: $ARGUMENTS
```

| `$ARGUMENTS` | Action |
|---|---|
| empty | Default flow: detect → write/update |
| `--show` | Print what *would* be written and the target file. Don't touch anything. |
| `--remove` | Find existing `scos-learn-vN` block in the memory file and delete it. |
| `--force <path>` | Skip auto-detection. Write to the given path. |

---

## 1. Detect the host agent's memory file

Probe in this order — first hit wins:

```bash
HOME_DIR="$HOME"
HOST=""
MEMFILE=""

# Claude Code (user-level)
if [ -f "$HOME_DIR/.claude/CLAUDE.md" ]; then
  HOST="claude-code"
  MEMFILE="$HOME_DIR/.claude/CLAUDE.md"
# Gemini CLI
elif [ -f "$HOME_DIR/.gemini/GEMINI.md" ]; then
  HOST="gemini-cli"
  MEMFILE="$HOME_DIR/.gemini/GEMINI.md"
# Codex
elif [ -f "$HOME_DIR/.codex/AGENTS.md" ]; then
  HOST="codex"
  MEMFILE="$HOME_DIR/.codex/AGENTS.md"
# Generic AGENTS.md (Aider, OpenCode, etc.)
elif [ -f "$HOME_DIR/AGENTS.md" ]; then
  HOST="agents-md-generic"
  MEMFILE="$HOME_DIR/AGENTS.md"
else
  HOST="unknown"
fi

echo "host=$HOST"
echo "memfile=$MEMFILE"
```

**If `HOST=unknown` and `$ARGUMENTS` does not contain `--force`:**

Tell the user:

> I couldn't auto-detect your agent's memory file. Common locations: `~/.claude/CLAUDE.md`, `~/.gemini/GEMINI.md`, `~/AGENTS.md`. Where should I write the STL/STG awareness block? Re-run as `/scos:learn --force <path>`, or create the file at one of the standard locations and re-run.

**Do not write to a file you can't identify.** Stop here.

**If `--force <path>` was given:** use `<path>` as `MEMFILE`. Create parent dir if needed.

---

## 2. Read the canonical content

The content lives inside this plugin at `${CLAUDE_PLUGIN_ROOT}/content/stl-stg-onboarding-v1.md`. **Read it verbatim with the Read tool — do not paraphrase, summarize, reorder, or annotate.** The content is canonical and version-locked to the marker block ID.

```bash
CONTENT_FILE="${CLAUDE_PLUGIN_ROOT}/content/stl-stg-onboarding-v1.md"
[ -f "$CONTENT_FILE" ] || { echo "ERROR: content file missing at $CONTENT_FILE"; exit 1; }
```

If `${CLAUDE_PLUGIN_ROOT}` is unset, this command was not invoked through Claude Code's plugin loader. Tell the user to run via the slash command (`/scos:learn`), not by reading this file manually.

---

## 3. Write strategy — idempotent versioned marker

The content file already begins with `<!-- scos-learn-v1:start -->` and ends with `<!-- scos-learn-v1:end -->`. The whole content is the block. **Inject as-is, marker comments included.**

### 3a. Detect existing block in `MEMFILE`

```bash
if [ -f "$MEMFILE" ]; then
  EXISTING_VERSION=$(grep -oE 'scos-learn-v[0-9]+:start' "$MEMFILE" | head -1 | grep -oE 'v[0-9]+')
else
  EXISTING_VERSION=""
fi
echo "existing=$EXISTING_VERSION"
```

### 3b. Decide action

| `EXISTING_VERSION` | Action |
|---|---|
| empty (no block) | **Append** content (preceded by `\n\n`) to end of `MEMFILE`. Create file if missing. |
| `v1` (same as current) | **Replace in place**: use Edit tool. `old_string` = entire region from `<!-- scos-learn-v1:start -->` through `<!-- scos-learn-v1:end -->` inclusive. `new_string` = freshly read content. Tell user "Refreshed scos-learn-v1 block". |
| older (`v0`, etc.) | **Replace in place** (same as v1 case but `old_string` matches the older marker pair). Tell user "Updated from <old> → v1". |
| newer (e.g. `v2` when this skill is v1) | **Stop.** Tell user "Newer block (vN) already present — `/scos:learn` skill is v1, won't downgrade. Update the skill via `/plugin update scos@scos-lab`." |

### 3c. Apply

**Append** (no existing block) — simplest path, use Bash:

```bash
# File doesn't exist yet → create with just the content
if [ ! -f "$MEMFILE" ]; then
  mkdir -p "$(dirname "$MEMFILE")"
  cat "$CONTENT_FILE" > "$MEMFILE"
else
  # File exists → append with separating blank lines
  printf '\n\n' >> "$MEMFILE"
  cat "$CONTENT_FILE" >> "$MEMFILE"
fi
```

**Replace** (existing block found) — use Python for atomic in-place replace, robust against marker version mismatches:

```bash
python3 - "$MEMFILE" "$CONTENT_FILE" <<'PYEOF'
import re, sys
mem_path, content_path = sys.argv[1], sys.argv[2]
with open(mem_path, encoding='utf-8') as f: text = f.read()
with open(content_path, encoding='utf-8') as f: new = f.read().rstrip()
pattern = r'<!-- scos-learn-v[0-9]+:start -->.*?<!-- scos-learn-v[0-9]+:end -->'
text, n = re.subn(pattern, new, text, count=1, flags=re.DOTALL)
if n == 0:
    sys.exit("ERROR: marker block not found despite earlier detection — file may have been edited mid-run.")
with open(mem_path, 'w', encoding='utf-8') as f: f.write(text)
print(f"Replaced 1 block in {mem_path}")
PYEOF
```

**Never use Write to overwrite an existing memory file.** That would clobber unrelated content.

---

## 4. Confirm to user

After successful write:

```
✓ STL/STG awareness injected into <MEMFILE>
  Block ID: scos-learn-v1
  Action: <appended | refreshed | upgraded from vN>

The agent now knows:
  - STL syntax basics ([A] -> [B] ::mod(...))
  - Three edge usage modes (Pointer / Event / Skill)
  - 5 common moments to reach for /scos:stg
  - Common /scos:stg commands

Try next:
  /scos:stg propagate "<topic relevant to your project>"
  /scos:stg ingest '[Concept] -> [Anchor] ::mod(confidence=0.9, rule="empirical", lesson="...")'
```

---

## 5. Mode: `--show`

Print the resolved `MEMFILE` path and the full content that *would* be written. Don't touch any file.

## 6. Mode: `--remove`

```bash
if ! grep -q "scos-learn-v[0-9]*:start" "$MEMFILE" 2>/dev/null; then
  echo "No scos-learn block found in $MEMFILE — nothing to remove."
  exit 0
fi

python3 - "$MEMFILE" <<'PYEOF'
import re, sys
mem_path = sys.argv[1]
with open(mem_path, encoding='utf-8') as f: text = f.read()
# Remove the block plus up to one preceding blank line
pattern = r'\n*<!-- scos-learn-v[0-9]+:start -->.*?<!-- scos-learn-v[0-9]+:end -->\n*'
text, n = re.subn(pattern, '\n', text, count=1, flags=re.DOTALL)
with open(mem_path, 'w', encoding='utf-8') as f: f.write(text)
print(f"Removed {n} block(s) from {mem_path}")
PYEOF
```

Confirm to user.

---

## 7. Edge cases

- **Memory file doesn't exist** (e.g. fresh agent install with no `~/.claude/CLAUDE.md`): create it with just the marked block. Use **Write** in this case (it's a new file, no clobber risk).
- **Memory file is read-only / permission denied**: report the OS error to the user, don't attempt sudo.
- **Both user-level and project-level `CLAUDE.md` exist** (Claude Code): write **only to user-level** (`~/.claude/CLAUDE.md`). Project-level is git-tracked; injecting auto-content there would pollute team commits.
- **Marker found but malformed** (e.g. start without end): refuse to overwrite. Tell user "Existing block looks corrupted — please remove manually then re-run."

---

*Skill protocol v1. Content version tracked at `content/stl-stg-onboarding-v1.md`. Bumping content (`v1` → `v2`) requires renaming the file, updating marker constants throughout this command, and bumping the plugin minor version.*
