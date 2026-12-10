# <Project name>
<One line: what this is and who uses it.>

## Commands
- Deps: `uv add <pkg>` / `uv add --dev <pkg>` / `uv remove <pkg>`. Never pip; never edit the lockfile.
- Run anything: `uv run <cmd>` (e.g. `uv run python -m <pkg>`)
- One test while iterating: `uv run python -m pytest -q tests/test_x.py::test_name`
- Done-check (format, lint, types, tests): `bash .claude/check.sh`

## How to write code
When rules conflict, the earlier one wins: readable > simple > needed now > not repeated.
- **Readable and explicit.** Write for a mid-level Python reader: plain functions, clear names, no metaprogramming or hidden magic. One-line docstrings on public functions and classes; comments explain why, never what.
- **Simple (KISS).** The simplest code that passes the tests.
- **Only what's needed (YAGNI).** No options, layers or generality the spec doesn't ask for.
- **DRY by the rule of three.** Tolerate a second copy; extract on the third, only if the result stays explicit.
- **Pure core, I/O at the edges.** Once a function both does I/O and makes decisions worth testing, move the decisions into pure functions. Small glue code stays inline.
- **Validate at the boundary.** Parse raw input (JSON, CLI args, env vars, DB rows) once, at the edge, into frozen dataclasses with `Enum`/`Literal` fields. Inside, trust the types; no defensive re-checks.
- **Fail fast.** Never swallow errors. Catch only where you can recover; otherwise let it propagate. Use built-in exceptions, plus a custom one only when a caller catches it to recover. Chain with `raise ... from err`.
- **Test behaviour, not internals.** Test through public functions. No mocks: plain values for the core, real temp files for the shell, a small hand-written fake for outside services.
- **Logging.** Stdlib `logging`: `log = logging.getLogger(__name__)` per module, configured once in the entry point. Log in the shell, not in the pure core.
- **Stdlib first.** Ask before adding a package or download not listed in the spec's **Dependencies**; listed ones are approved once the plan is accepted.
- Type-annotate public functions. No `# type: ignore` or `# noqa` without a reason comment.

## Workflow
- Specs live in `specs/`: `project.md` for structure, one file per feature. Write them with `/blueprint:draft`, implement them with `/blueprint:construct`; don't widen scope.
- Test-first, for each R# in the spec and for every bug: write the test (name a spec's tests after their R#, e.g. `test_r2_rejects_empty_file`), run it and confirm it fails for the right reason, then write the simplest code that passes. Do red and green in the same turn; the check hook won't let a turn end on a failing test.
- Show evidence (command + result) instead of saying "done".

## Gotchas

## Compact instructions
When compacting, keep: the spec path, modified files, failing tests, and decisions made.
