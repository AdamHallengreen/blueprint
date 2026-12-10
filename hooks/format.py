# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""After Claude or a subagent edits a Python file: format it, apply safe lint fixes, arm the check.

Runs silently. Unused imports and variables (F401, F841) are left alone: Claude often
adds an import one edit before the code that uses it.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

event = json.load(sys.stdin)
file = Path(event["tool_input"]["file_path"])
# The checkout that holds the file: the project, or a subagent's worktree of it.
root = next((d for d in file.parents if (d / ".claude/check.sh").exists()), None)

# Only Python files, and only in projects set up with /blueprint:foundation.
if file.suffix not in {".py", ".pyi"} or root is None:
    sys.exit(0)

# Tell the Stop or SubagentStop hook this agent changed Python, and where (it spots
# shell edits itself). One marker per agent, so parallel subagents don't share attempt
# counts. Keep an existing marker: it holds the attempt count.
agent = event.get("agent_id", "main")
marker = Path(tempfile.gettempdir(), f"claude-check-{event['session_id']}-{agent}")
if not marker.exists():
    marker.write_text(json.dumps({"root": str(root), "attempts": 0}))


def ruff(*args: str) -> None:
    subprocess.run(
        ["uv", "run", "--frozen", "ruff", *args, str(file)],
        cwd=root,
        capture_output=True,
        check=False,
    )


ruff("format")
ruff("check", "--fix", "--unfixable", "F401,F841")
