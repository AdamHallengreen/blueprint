---
name: draft
description: Interview the user, then write a short, testable spec for a new project or feature. Run before planning anything non-trivial.
argument-hint: "[project|feature] <one-line idea>"
disable-model-invocation: true
---

Turn "$ARGUMENTS" into a spec that a fresh session can implement without asking anything. Do not write code. Specs live in `specs/`: `specs/project.md` for the project, `specs/<slug>.md` for each feature, where `<slug>` is a short kebab-case name for the idea. If the first word of the arguments isn't `project` or `feature`, write a feature spec when `specs/project.md` exists, else a project spec.

1. **Look first, ask second.** Read CLAUDE.md, `specs/project.md` if it exists, and only the few files the work touches (use the Explore subagent if it's more than about 5). Never ask what the code already answers.
2. **Settle dependencies early.** Before interviewing, list the packages (not already in `pyproject.toml`) and downloads (models, datasets, other files) the work needs. Put any real choice between them into the interview.
3. **Interview** with AskUserQuestion: at most 3 rounds of up to 4 questions. Skip the obvious; put your recommended option first.
   - **Project:** ask about structure, not features: modules and what each owns, data flow, entry points, config, and the order features should come in.
   - **Feature:** ask about scope edges, data shape, failure behaviour and trade-offs.
4. **Write the spec**, under about 60 lines, so a fresh session reads all of it and every decision is made. In **Dependencies**, give each package as its `uv add` command and each download with its source and rough size, or write "None". Accepting the `/blueprint:construct` plan approves everything listed there.
   - **Project** (`specs/project.md`): high level only. No feature requirements; each feature gets its own spec.
     ```
     # <Name>
     Goal: <one sentence: who gets what>
     ## Dependencies      – packages and downloads the whole project needs
     ## Structure         – packages/modules and what each owns; data flow; entry points
     ## Conventions       – config, data locations, how a feature plugs in
     ## Scaffold          – exactly what /blueprint:construct creates: folders, config files, empty entry
                           points, a smoke test. No feature code.
     ## Features          – ordered list, one line each: `<slug>`: what it adds
     ## Out of scope      – what we are NOT doing
     ## Done when         – commands that prove the scaffold works
     ## Open questions    – only if any remain
     ```
   - **Feature** (`specs/<slug>.md`):
     ```
     # <Name>
     Goal: <one sentence: who gets what>
     ## Dependencies      – new packages and downloads, or "None"
     ## Behaviour         – numbered, observable requirements (R1, R2…)
     ## Out of scope      – what we are NOT doing
     ## Touches           – files/modules to change, and existing patterns to copy
     ## Edge cases        – each with the expected result
     ## Done when         – the tests or commands that prove each R#
     ## Run once          – slow jobs (the real pipeline, training) that /blueprint:construct runs
                           once at the end, with what a good result looks like; only if any
     ## Open questions    – only if any remain
     ```
   - **Project only:** if CLAUDE.md still has its placeholder title (`# <Project name>`) and description, replace them with the project's name and its Goal.
5. Reply in 3 lines or fewer: the spec path, any open questions, and "Run `/clear`, then `/blueprint:construct <spec path>`."
