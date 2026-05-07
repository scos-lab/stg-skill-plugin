#!/usr/bin/env python3
"""
PreCompact hook for the SCOS plugin.

Two responsibilities, executed in order:

  1. Run `stg feedback session-end` against the user's STG (telemetry flush,
     Hebbian co-activation edges, salience decay, prune, save). Graceful no-op
     if the stg-engine venv hasn't been bootstrapped yet.

  2. Print the canonical STL compaction protocol (loaded verbatim from
     content/compact-protocol-v1.md) to stdout. Claude Code's PreCompact
     hook contract feeds this into the compaction prompt, biasing the model
     toward producing STL-ingest-ready edges instead of free-form prose.

Exit code is always 0 (don't block compaction). Failures are reported on
stderr where the user can see them but don't abort the compact.

Plugin-resolved paths:
  ${CLAUDE_PLUGIN_ROOT}/content/compact-protocol-v1.md   ← protocol text
  ~/.stg/venv/bin/stg          (POSIX)                   ← stg-engine CLI
  ~/.stg/venv/Scripts/stg.exe  (Windows)
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def _stg_executable() -> Path | None:
    """Locate the stg CLI that this plugin's bootstrap installed.

    Returns None if the venv hasn't been created yet (first run before
    /scos:stg has triggered bootstrap).
    """
    home = Path.home()
    candidates = [
        home / ".stg" / "venv" / "bin" / "stg",            # POSIX
        home / ".stg" / "venv" / "Scripts" / "stg.exe",     # Windows
    ]
    for path in candidates:
        if path.is_file() and os.access(path, os.X_OK):
            return path
    return None


def _run_session_end() -> None:
    """Step 1 — flush telemetry, decay salience, prune, save."""
    stg = _stg_executable()
    if stg is None:
        print(
            "[scos:precompact] stg-engine not bootstrapped yet — "
            "skipping session-end. Run /scos:stg stats once to install.",
            file=sys.stderr,
        )
        return

    try:
        result = subprocess.run(
            [str(stg), "feedback", "session-end"],
            capture_output=True,
            text=True,
            timeout=25,
        )
    except subprocess.TimeoutExpired:
        print("[scos:precompact] session-end timed out after 25s — skipped.", file=sys.stderr)
        return
    except Exception as exc:  # pragma: no cover — defensive
        print(f"[scos:precompact] session-end failed to launch: {exc}", file=sys.stderr)
        return

    if result.returncode == 0:
        for line in result.stdout.strip().splitlines():
            print(f"[scos:precompact] {line}", file=sys.stderr)
    else:
        stderr_tail = (result.stderr or "").strip().splitlines()[-3:]
        print(
            f"[scos:precompact] session-end exited {result.returncode}: "
            + " | ".join(stderr_tail),
            file=sys.stderr,
        )


def _print_protocol() -> None:
    """Step 2 — emit the STL compaction protocol to stdout for Claude."""
    plugin_root = os.environ.get("CLAUDE_PLUGIN_ROOT")
    if not plugin_root:
        print(
            "[scos:precompact] CLAUDE_PLUGIN_ROOT unset — hook invoked outside "
            "Claude Code? Skipping protocol injection.",
            file=sys.stderr,
        )
        return

    protocol_path = Path(plugin_root) / "content" / "compact-protocol-v1.md"
    if not protocol_path.is_file():
        print(
            f"[scos:precompact] protocol file missing at {protocol_path}",
            file=sys.stderr,
        )
        return

    sys.stdout.write(protocol_path.read_text(encoding="utf-8"))
    sys.stdout.flush()


def main() -> int:
    _run_session_end()
    _print_protocol()
    return 0


if __name__ == "__main__":
    sys.exit(main())
