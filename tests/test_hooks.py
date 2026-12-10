"""Tests for the hooks: pipe an event into each script, as Claude Code does.

Run with `uvx pytest tests`. Each test builds a small git repo whose check.sh
fails while any Python file contains the word BROKEN.
"""

import json
import os
import subprocess
from pathlib import Path

import pytest

HOOKS = Path(__file__).parents[1] / "hooks"
CHECK = "#!/usr/bin/env bash\n! grep -rq BROKEN --include='*.py' .\n"


@pytest.fixture
def env(tmp_path: Path) -> dict[str, str]:
    """Environment whose temp dir, where the hooks keep their state, is private to the test."""
    tmp = tmp_path / "tmp"
    tmp.mkdir()
    return {**os.environ, "TMP": str(tmp), "TEMP": str(tmp), "TMPDIR": str(tmp)}


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A committed git repo set up with check.sh and one Python file."""
    root = tmp_path / "project"
    (root / ".claude").mkdir(parents=True)
    (root / ".claude/check.sh").write_text(CHECK, newline="\n")
    (root / "app.py").write_text("x = 1\n")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(root)]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-qm", "init"], check=True)
    return root


def run_hook(name: str, event: dict, env: dict[str, str]) -> dict:
    """Run a hook script with the event on stdin; return its JSON output, or {} if none."""
    result = subprocess.run(
        ["uv", "run", "--script", "--quiet", str(HOOKS / name)],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    return json.loads(result.stdout) if result.stdout.strip() else {}


def prompt(root: Path, env: dict[str, str]) -> dict:
    """Run the hook as when the user sends a message in root, starting a turn."""
    event = {"session_id": "s", "cwd": str(root), "hook_event_name": "UserPromptSubmit"}
    return run_hook("verify_on_stop.py", event, env)


def stop(root: Path, env: dict[str, str], *, active: bool = False) -> dict:
    """Run the Stop hook for the main session working in root."""
    event = {"session_id": "s", "cwd": str(root), "stop_hook_active": active}
    return run_hook("verify_on_stop.py", event, env)


def edit(file: Path, env: dict[str, str]) -> dict:
    """Run the format hook as after Claude's Edit tool changed file."""
    event = {
        "session_id": "s",
        "cwd": str(file.parent),
        "tool_input": {"file_path": str(file)},
    }
    return run_hook("format.py", event, env)


def test_green_check_says_nothing(project: Path, env: dict[str, str]) -> None:
    assert stop(project, env) == {}


def test_edit_tool_change_that_breaks_check_blocks(
    project: Path, env: dict[str, str]
) -> None:
    (project / "app.py").write_text("x = 'BROKEN'\n")
    edit(project / "app.py", env)

    assert stop(project, env)["decision"] == "block"


def test_shell_change_that_breaks_check_blocks(
    project: Path, env: dict[str, str]
) -> None:
    assert prompt(project, env) == {}  # prints nothing: Claude would see it
    (project / "new.py").write_text("x = 'BROKEN'\n")  # as sed or a heredoc would

    assert stop(project, env)["decision"] == "block"


def test_your_changes_between_turns_dont_block(
    project: Path, env: dict[str, str]
) -> None:
    stop(project, env)
    (project / "app.py").write_text("x = 'BROKEN'\n")  # your work in progress
    prompt(project, env)

    assert stop(project, env) == {}


def test_known_red_check_is_not_rerun(project: Path, env: dict[str, str]) -> None:
    (project / "app.py").write_text("x = 'BROKEN'\n")
    stop(project, env)  # finds it red
    (project / ".claude/check.sh").write_text("touch ran\nexit 1\n", newline="\n")
    prompt(project, env)

    assert "still failing" in stop(project, env)["systemMessage"]
    assert not (project / "ran").exists()


def test_red_check_after_giving_up_only_warns(
    project: Path, env: dict[str, str]
) -> None:
    stop(project, env)
    (project / "app.py").write_text("x = 'BROKEN'\n")
    outputs = [stop(project, env, active=i > 0) for i in range(4)]

    assert [o.get("decision") for o in outputs] == ["block", "block", "block", None]
    assert "still fails" in outputs[-1]["systemMessage"]
    later_turn = stop(project, env)
    assert "decision" not in later_turn
    assert "still failing" in later_turn["systemMessage"]


def test_red_check_found_without_changes_only_warns(
    project: Path, env: dict[str, str]
) -> None:
    (project / "app.py").write_text(
        "x = 'BROKEN'\n"
    )  # red before this session's first stop

    output = stop(project, env)

    assert "decision" not in output
    assert "still failing" in output["systemMessage"]


def test_removed_worktree_is_forgotten(project: Path, env: dict[str, str]) -> None:
    (project / "app.py").write_text("x = 'BROKEN'\n")
    edit(project / "app.py", env)
    project.rename(project.with_name("gone"))  # as `git worktree remove` would

    assert stop(project, env) == {}
