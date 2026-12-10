# blueprint: a lean Claude Code plugin for spec-first Python (uv · ruff · ty)

Makes Claude Code work spec-first, write simple code, and refuse to call work "done"
until format, lint, types and tests pass.

Blue boxes are what **you** do; green boxes are what the **plugin** does; yellow
diamonds are checks and reviewers. A dashed arrow is a loop: a check or reviewer sends
the work back.

## Set up a project (once)

```mermaid
flowchart TD
  U1["<b>You</b><br/>run<br/>/blueprint:foundation,<br/>answer 3 questions:<br/>dataclasses or pydantic,<br/>logging, GitHub repo"]
  P1["<b>Plugin</b><br/>sets up git, uv, ruff,<br/>ty, pytest, check.sh,<br/>CLAUDE.md, GitHub repo"]
  U2["<b>You</b><br/>run /blueprint:draft<br/>project &lt;idea&gt;,<br/>answer the interview"]
  P2["<b>Plugin</b><br/>writes specs/project.md:<br/>structure, dependencies,<br/>list of features"]
  U3["<b>You</b><br/>/clear, run<br/>/blueprint:construct<br/>specs/project.md"]
  P3["<b>Plugin</b><br/>builds the scaffold<br/>(no features), with the<br/>plan, checks and reviews<br/>shown below"]
  U4["<b>You</b><br/>commit"]
  U1 --> P1 --> U2 --> P2 --> U3 --> P3 --> U4
  classDef you fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef plugin fill:#dcfce7,stroke:#16a34a,color:#14532d
  class U1,U2,U3,U4 you
  class P1,P2,P3 plugin
```

## Build a feature (repeat)

```mermaid
flowchart TD
  U1["<b>You</b><br/>run /blueprint:draft<br/>feature &lt;idea&gt;,<br/>answer the interview"]
  P1["<b>Plugin</b><br/>writes specs/&lt;slug&gt;.md:<br/>requirements,<br/>dependencies"]
  U2["<b>You</b><br/>/clear, run<br/>/blueprint:construct,<br/>choose new branch,<br/>current branch or worktree"]
  P2["<b>Plugin</b><br/>writes the plan"]
  C0{"<b>You</b><br/>approve<br/>the plan?"}
  P3["<b>Plugin</b><br/>installs dependencies;<br/>for each R#: a failing test,<br/>then code until it passes"]
  C1{"check.sh<br/>green?"}
  C2{"inspector:<br/>PASS?"}
  P4["<b>Plugin</b><br/>/simplify, then<br/>/code-review high --fix"]
  C3{"check.sh<br/>green?"}
  P5["<b>Plugin</b><br/>runs the spec's<br/>Run once jobs"]
  C4{"Stop hook:<br/>check.sh green?"}
  U3["<b>You</b><br/>review the diff,<br/>merge (worktree only),<br/>commit"]
  U1 --> P1 --> U2 --> P2 --> C0
  C0 -->|yes| P3 --> C1
  C0 -.->|changes| P2
  C1 -->|yes| C2
  C1 -.->|no: fix| P3
  C2 -->|PASS| P4
  C2 -.->|gaps| P3
  P4 --> C3
  C3 -->|yes| P5
  C3 -.->|no: fix| P4
  P5 -.->|a run fails| P3
  P5 --> C4
  C4 -->|yes| U3
  C4 -.->|"no: fix (up to 3 tries)"| P3
  C4 -.->|still failing after 3| U3
  U3 -->|next feature| U1
  classDef you fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
  classDef plugin fill:#dcfce7,stroke:#16a34a,color:#14532d
  classDef check fill:#fef9c3,stroke:#ca8a04,color:#713f12
  class U1,U2,U3,C0 you
  class P1,P2,P3,P4,P5 plugin
  class C1,C2,C3,C4 check
```

The plugin runs `check.sh` itself while it works (the first two checks). The Stop hook is
the backstop: when Claude (or a subagent) tries to stop after changing Python during its
turn, whether through an edit or a shell command, the hook runs `check.sh` and, if it
fails, sends Claude back to fix it, up to 3 times before handing over to you. Changes you
make yourself between turns don't count as Claude's. A check that was already red and that
the turn didn't touch only warns you, and so does a check slower than 120 s: checks must stay fast so builds can run unattended. `/blueprint:construct`
times the check before it starts, while you are still there. Another hook formats every
Python edit. `/clear` before `/blueprint:construct` makes the build start from the spec
alone.

## What's inside

| Part | What it does |
| --- | --- |
| `/blueprint:foundation` | Sets up git, uv, ruff, ty, pytest, `check.sh`, `CLAUDE.md` and an optional GitHub repo. No features. |
| `/blueprint:draft` | Interviews you, then writes a short spec to `specs/`, including the packages and downloads it needs. |
| `/blueprint:construct` | Asks where to build (new branch, current branch or a subagent's worktree), plans, implements test-first, checks the result against the spec, runs `/simplify` and `/code-review high --fix`, then runs the spec's **Run once** jobs on the final code. |
| `inspector` agent | Reports requirements the code misses and changes the spec didn't ask for. |
| Hooks | Format each edited Python file; run `check.sh` before Claude or a subagent stops. |

## Install

You need [uv](https://docs.astral.sh/uv/), git and bash (on Windows, Git Bash on `PATH`).
The [GitHub CLI](https://cli.github.com/) is optional: `/blueprint:foundation` uses it to
create a repo. Each project gets ruff, ty and pytest as dev dependencies; install ty
globally (`uv tool install ty`) only for the type-checking language server.

In Claude Code:

```
/plugin marketplace add /path/to/blueprint
/plugin install blueprint@blueprint
```

Install for your user: the hooks do nothing in a project until `/blueprint:foundation` runs there.

## Remove

`/plugin uninstall blueprint@blueprint`, then `/plugin marketplace remove blueprint`.
