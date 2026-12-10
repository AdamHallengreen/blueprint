# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Before Claude or a subagent ends a turn in which it changed Python: run .claude/check.sh.

Registered for UserPromptSubmit, Stop and SubagentStop. When you send a message, it notes
the state of the Python files, so changes you made between turns aren't taken for
Claude's. Python counts as changed when the agent edited a .py file (format.py leaves a
marker) or when the Python files differ from the turn's start, which also catches edits
made through the shell. A subagent in its own worktree has no turn start there; it is
compared with the last check of that worktree. The check runs in that checkout.

If the check fails, the agent gets the last lines of output and keeps working. After 3
failed attempts in one turn it may stop. A check that is red without this turn's changes
only warns you, and isn't rerun until the files change. A check slower than SLOW_SECONDS
also warns.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MAX_ATTEMPTS = 3
TAIL_LINES = 40
SLOW_SECONDS = 120


def find_root(path: Path) -> Path | None:
    """The nearest folder, from path upwards, that has a .claude/check.sh."""
    return next(
        (d for d in (path, *path.parents) if (d / ".claude/check.sh").exists()), None
    )


def python_fingerprint(root: Path) -> str:
    """Hash of the current commit and every uncommitted change to a Python file."""

    def git(*args: str) -> bytes:
        # Outside a git repo both commands print nothing; then only format.py's marker
        # arms the check.
        return subprocess.run(
            ["git", *args], cwd=root, capture_output=True, check=False
        ).stdout

    status = git(
        "status", "--porcelain", "-z", "--no-renames", "-uall", "--", "*.py", "*.pyi"
    )
    digest = hashlib.sha256(git("rev-parse", "HEAD") + status)
    for entry in filter(None, status.split(b"\0")):
        path = root / os.fsdecode(entry[3:])
        if path.is_file():
            digest.update(path.read_bytes())
    return digest.hexdigest()


def state_file(name: str, root: Path) -> Path:
    """The temp file that holds the named state of the checkout at root."""
    key = hashlib.sha256(str(root).encode()).hexdigest()[:16]
    return Path(tempfile.gettempdir(), f"claude-{name}-{key}")


def reply(**fields: str) -> None:
    """Print the hook's answer to Claude Code and end."""
    print(json.dumps(fields))
    sys.exit(0)


event = json.load(sys.stdin)
session = event["session_id"]

# A new turn: note where the Python files stand. Print nothing: Claude would see it.
if event.get("hook_event_name") == "UserPromptSubmit":
    root = find_root(Path(event["cwd"]))
    if root is not None:
        state_file(f"turn-{session}", root).write_text(python_fingerprint(root))
    sys.exit(0)

# format.py creates this marker when the agent edits a .py file; this hook keeps it,
# with the attempt count, while a failure is being fixed.
marker = Path(
    tempfile.gettempdir(), f"claude-check-{session}-{event.get('agent_id', 'main')}"
)
armed = json.loads(marker.read_text()) if marker.exists() else None
root = Path(armed["root"]) if armed else find_root(Path(event["cwd"]))
# Not set up, or a worktree removed since it was edited.
if root is None or not (root / ".claude/check.sh").exists():
    marker.unlink(missing_ok=True)
    sys.exit(0)

# The last check of this checkout, by any session: shared, since it describes the files.
last_file = state_file("check-root", root)
last = json.loads(last_file.read_text()) if last_file.exists() else None
fingerprint = python_fingerprint(root)
# What the files are compared with: the turn's start or, without one (a subagent's own
# worktree), the last check. Neither yet: unknown, so the check runs but only warns.
turn_file = state_file(f"turn-{session}", root)
if turn_file.exists():
    baseline = turn_file.read_text()
else:
    baseline = last["fingerprint"] if last else None
changed = armed is not None or (baseline is not None and fingerprint != baseline)

if not changed and baseline is not None:
    # The turn left Python alone. Report the last check of these files without rerunning
    # it; files you changed between turns go unchecked until Claude changes Python.
    if last == {"fingerprint": fingerprint, "green": False}:
        reply(systemMessage=f"check.sh in {root} is still failing.")
    sys.exit(0)

start = time.monotonic()
result = subprocess.run(
    # which() searches PATH, so Windows finds Git Bash rather than WSL's bash.exe.
    [shutil.which("bash") or "bash", str(root / ".claude/check.sh")],
    cwd=root,
    capture_output=True,
    text=True,
    check=False,
)
seconds = time.monotonic() - start
green = result.returncode == 0
last_file.write_text(json.dumps({"fingerprint": fingerprint, "green": green}))
slow = ""
if seconds > SLOW_SECONDS:
    slow = (
        f" check.sh took {seconds:.0f} s; keep it under {SLOW_SECONDS} s,"
        " or unattended builds stall on it."
    )

if green:
    marker.unlink(missing_ok=True)
    if slow:
        reply(systemMessage=slow.strip())
    sys.exit(0)

# Red on first sight, with no change known to come from this turn. Warn rather than
# make Claude fix it unasked.
if not changed:
    reply(systemMessage=f"check.sh in {root} is still failing.{slow}")

# Count attempts within this turn only; stop_hook_active is false on the turn's first stop.
attempts = (armed["attempts"] if armed and event["stop_hook_active"] else 0) + 1
if attempts > MAX_ATTEMPTS:
    marker.unlink(missing_ok=True)
    reply(
        systemMessage=f"check.sh in {root} still fails after {MAX_ATTEMPTS} attempts; over to you.{slow}"
    )
marker.write_text(json.dumps({"root": str(root), "attempts": attempts}))

output = (result.stdout + result.stderr).strip().splitlines()
reason = "\n".join(
    [
        f"check.sh failed (attempt {attempts}/{MAX_ATTEMPTS}).",
        "Fix the root cause; don't skip, weaken or delete tests.",
        "",
        *output[-TAIL_LINES:],
    ]
)
reply(
    decision="block", reason=reason, **({"systemMessage": slow.strip()} if slow else {})
)
