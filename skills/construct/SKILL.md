---
name: construct
description: Plan and implement a spec from specs/, either in this session or by a subagent in its own git worktree, then review the result against the spec.
argument-hint: "<spec path>"
disable-model-invocation: true
---

Implement the spec at "$ARGUMENTS" (if empty, the newest file in `specs/`). Don't widen its scope.

1. **Read** the spec and CLAUDE.md. For `specs/project.md`, build only its **Scaffold** section: structure and configuration, no feature code.
2. **Preflight**, while the user is still at the keyboard: run `time bash .claude/check.sh`. If it fails, or takes over 60 seconds, say so now and ask in step 3 whether to fix that first. The Stop hook makes Claude fix any red check it causes and warns when a check takes over 120 s, so a slow or red start stalls the unattended part. Also run `git status --short -- .claude/check.sh .claude/settings.json .claude/rules CLAUDE.md ruff.toml pyproject.toml uv.lock`, to know whether blueprint's setup is committed.
3. **Ask where and on which branch** with one AskUserQuestion, recommending one option and putting it first:
   - **This session, new branch:** `git switch -c <slug>`, named after the spec file. Recommended for features: a branch per feature gives `/code-review` and `/security-review` a clear diff to review.
   - **This session, current branch:** recommended for `specs/project.md` and one-line changes.
   - **Own worktree, by a subagent:** works on its own new branch, so your folder stays free for other work. The worktree only has what's committed, so this option commits the spec file if it isn't yet. If preflight found uncommitted setup files, name them in this option: choosing it commits them too, because without a committed `.claude/check.sh` the hooks never check the worktree. Other uncommitted changes stay behind, and gitignored files (data, `.env`) are only copied if listed in `.worktreeinclude`; name any the spec's **Done when** or **Run once** needs.
4. **Plan.** Enter plan mode and write a plan: where it runs, the packages and downloads from the spec's **Dependencies**, one step per R# (test first), then review, clean-up, and last the spec's **Run once** jobs. They run once, after the clean-up, because any later code edit makes their results stale. Accepting the plan approves those dependencies; anything not in the spec still needs asking.
5. **Implement** everything except **Run once**.
   - **This session:** switch branch if chosen, install the dependencies, then follow the plan and CLAUDE.md's workflow.
   - **Worktree:** commit the spec and any setup files named in step 3, if needed (`docs: spec <slug>`, or `chore: blueprint setup and spec <slug>`), note the commit (`git rev-parse HEAD`), then call the Agent tool with `subagent_type: "general-purpose"` and `isolation: "worktree"`. Its prompt holds the spec path, the accepted plan in full, and these orders: "If `<spec path>` is missing, stop and say so: the worktree started from the wrong commit (`worktree.baseRef` must be `head`). Run `uv sync` first, so the format hook doesn't time out building the environment. Install the listed dependencies with `uv add`; ask nothing else. Follow CLAUDE.md: test first for each R#, `bash .claude/check.sh` green. Don't run the spec's Run once jobs yet; they come later. Commit your work on the worktree branch. Reply with the worktree path, branch name and the check output."
6. **Review** with the `inspector` agent. For a worktree, give it the spec path, the worktree path and the base commit from step 5. Fix real gaps (in a worktree, send them back to the same subagent with SendMessage).
7. **Clean up.** Run `/simplify`, then `/code-review high --fix`, so the bug review also covers simplify's edits. Tell `/simplify` to change only files this spec adds or owns: an edit to shared code makes every result that depends on it stale. Then `bash .claude/check.sh` green. For a worktree, send these orders to the same subagent with SendMessage, and have it commit.
8. **Run once:** run the spec's **Run once** jobs on the cleaned-up code, if it has any (in a worktree, by the same subagent, which commits the results).
9. **Reply** in 5 lines or fewer: what was built, the inspector's verdict, what the clean-up changed, the check result and the Run once results. For a worktree, also the branch and the commands to finish, which you don't run: `git merge <branch>`, then `git worktree remove <path>`. End with the next step: "review the diff, then commit" (worktree: "then merge").
