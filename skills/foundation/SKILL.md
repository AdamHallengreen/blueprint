---
name: foundation
description: Set up the current folder, new or existing, as a uv Python project wired for blueprint (git, uv, ruff, ty, pytest, check script, CLAUDE.md rules, optional GitHub repo).
argument-hint: "[app|lib]"
disable-model-invocation: true
---

Set up this project for blueprint. Never overwrite a file that already exists; if one does, say so and show what you would have added.

1. Check the folder: is it a git repo, does it have an `origin` remote (`git remote get-url origin`), and is the GitHub CLI logged in (`gh auth status`)?
2. Ask with AskUserQuestion, all questions in one call, the default option first:
   - **Input types at the boundary:** stdlib frozen dataclasses (default), or pydantic.
   - **Logging:** stdlib `logging` (default), loguru, structlog, or no logging.
   - **GitHub repo:** private (default), public, or none. Skip this question if the folder already has an `origin` remote or `gh` isn't logged in.
3. Set up uv, depending on what the folder holds. Always pass `--vcs none`; step 8 sets up git.
   - **Nothing yet:** `uv init --package` (or `uv init --lib` if "$ARGUMENTS" is `lib`). Both use the `src/` layout, so tests can import the code.
   - **Code but no `pyproject.toml`:** `uv init --bare`, then `uv add -r requirements.txt` if that file exists. Add no sample code.
   - **A `pyproject.toml` without a `[project]` table** (Poetry, for example): stop. Say it needs converting to a standard `[project]` table first, because uv ignores the dependencies it lists.
4. Run `uv add --dev ruff ty pytest`, plus `uv add pydantic`, `uv add loguru` or `uv add structlog` for any non-default choice.
5. Copy these files from `${CLAUDE_SKILL_DIR}` into the project:
   - `check.sh` to `.claude/check.sh`
   - `CLAUDE.md` to `CLAUDE.md`. If a `CLAUDE.md` exists, copy it to `.claude/rules/blueprint.md` instead, without the title, the one-line description and **Gotchas**; Claude Code loads that file alongside CLAUDE.md. Point out any line in the existing CLAUDE.md that contradicts it.
   - `ruff.toml` to `ruff.toml` (skip it if `pyproject.toml` already has a `[tool.ruff]` section)
   - `gitignore` to `.gitignore`. If a `.gitignore` exists, append the lines it lacks instead.
   - In `.claude/settings.json` (create it, or add the key to an existing one), set `"worktree": {"baseRef": "head"}`, so `/blueprint:construct`'s worktree subagents start from the current commit rather than `main`.
6. Make the copied rules match the answers to step 2 by editing only these two rules:
   - pydantic: in **Validate at the boundary**, parse "into pydantic models; use frozen dataclasses inside".
   - loguru: the **Logging** rule becomes "loguru: `from loguru import logger`, configured once in the entry point. Log in the shell, not in the pure core."
   - structlog: the **Logging** rule becomes "structlog: `log = structlog.get_logger()`, configured once in the entry point; log key-value events. Log in the shell, not in the pure core."
   - No logging: delete the **Logging** rule.
7. Run the checks:
   - **New project:** run `bash .claude/check.sh` and fix what it reports in the starter code.
   - **Existing project:** run `time bash .claude/check.sh` (it runs every step even after one fails) and summarize what each step reports. Don't fix anything unasked. Warn that the check hook will make Claude fix these failures on the first turn that edits Python, so it's best to fix them first in their own commit, or loosen `ruff.toml`. If the check takes over 60 seconds, say that checks must stay fast (the Stop hook warns above 120 s, and unattended builds stall on slow checks), time the steps one by one and point to the slowest.
8. Git:
   - **Not a git repo yet:** `git init`. Check `git status --short` for anything that shouldn't be committed (secrets such as keys or tokens, large data files) and add it to `.gitignore`. Then commit everything as "Set up project with blueprint".
   - **Existing repo:** don't commit; leave init's changes for the user to review.
   - **GitHub, if chosen in step 2:** `gh repo create <name> --private --source=. --remote=origin --push` (`--public` if chosen). `<name>` is the folder name, or the `owner/name` the user typed. A repo with no commits yet can't be pushed: create it without `--push` and say so.
9. Reply in 4 lines or fewer: what you created and chose, the GitHub URL if any, and the next step. New project: "`/blueprint:draft project <idea>`, then `/blueprint:construct specs/project.md`." Existing project: "get `check.sh` green, then `/blueprint:draft feature <idea>` and `/blueprint:construct` for the next change." If `gh` wasn't logged in, add: "To link GitHub later: `gh auth login`, then `gh repo create --private --source=. --push`."
