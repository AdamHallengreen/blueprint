# blueprint
A Claude Code plugin for spec-first Python (uv, ruff, ty, pytest). `README.md` explains what each part does and how to install it.

## Layout
- `.claude-plugin/`: `plugin.json` (manifest, plus the ty language server) and `marketplace.json` (lets `/plugin marketplace add <this folder>` find the plugin).
- `skills/foundation/`: `/blueprint:foundation [app|lib]`, sets up a project, plus the templates it copies (`CLAUDE.md`, `check.sh`, `ruff.toml`, `gitignore`). The templates are for target projects, not config for this repo.
- `skills/draft/`: `/blueprint:draft [project|feature] <idea>`, writes `specs/project.md` (structure only) or `specs/<slug>.md`.
- `skills/construct/`: `/blueprint:construct <spec>`, asks this session vs a subagent in its own worktree, plans, implements, reviews.
- `agents/inspector.md`: checks a diff against its spec.
- `hooks/hooks.json` registers `format.py` (after Edit/Write) and `verify_on_stop.py` (`UserPromptSubmit`, to note the turn's start, plus `Stop` and `SubagentStop`). They act in the checkout the agent works in, so a worktree subagent checks its worktree, and do nothing until the project has `.claude/check.sh` (created by `foundation`).
- `tests/test_hooks.py`: pipes events into the hooks against a temp git repo.

## Principles
- Lean: every file stays short enough to read in a few minutes. Prefer removing to adding.
- Hooks are stdlib-only Python run with `uv run --script`; they must work on Windows (Git Bash), macOS and Linux.
- A plugin's `settings.json` can't set `worktree.baseRef`, so `foundation` writes it into each project.

## Check before saying done
- `uvx ruff format hooks tests`
- `uvx ruff check --no-cache --config skills/foundation/ruff.toml hooks tests`
- `uvx pytest -q -p no:cacheprovider tests`
- `claude plugin validate .`
- To try a change: `/plugin marketplace update blueprint`, then `/reload-plugins` (or restart Claude Code).

Docs: https://code.claude.com/docs/en/plugins-reference · https://code.claude.com/docs/en/plugin-marketplaces · https://code.claude.com/docs/en/hooks · https://code.claude.com/docs/en/skills
