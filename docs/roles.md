# Roles
This file applies only to an agent that was started with a role: **head** or **hand**. The role is given in the first lines of the start message (see "Starting"). If you were started without a role, ignore this file; `docs/workflow.md` applies to you as it is.

A role is not tied to a tool or a model. Which hands exist, and how many run at once, is decided outside the repository.

Each run of an agent has its own worktree, which is removed when the run ends: only what is committed survives. Feature branches are never pushed, because only the integration command sends work to the remote.

Like `docs/workflow.md`, this file is shared by every project and is replaced as a whole when the template changes. Do not edit it in a project.

## Who Does What
- **Human:** designs and decides, and releases: opens and merges the pull request from `develop` to `main`.
- **Head:** runs one task per start: `plan` (with the human), `unblock`, or `wrap` (see "Head Tasks"). Does not implement.
- **Hand:** implements one unit of work on its feature branch, exactly as its `plan.md` says, and integrates it into `develop` itself. The tests are its review: the work is done when the verify command, the integration command, and the automatic verification of `develop` pass.

## Starting
The start message begins with these lines:
```text
Role: hand
Branch: feature/<unit>
```
```text
Role: head
Task: plan docs/features/<Feature>.md | unblock feature/<unit> | wrap docs/features/<Feature>.md
```
A hand whose checked-out branch is not the one named stops without changing anything.

## Who Writes What
| What | Who |
|---|---|
| Code and tests | The hand |
| `plan.md` | The head writes it. The hand on that branch checks off items and fills in Blocked, and changes nothing else in it. |
| `Head-Note:` lines in commit messages | The hand |
| The Units of Work list in a feature spec | The head |
| Record documents (`decisions.md`, `glossary.md`, `surprise.md`, `evolution.md`) | The head |
| `README.md`, and proposals to change a feature spec | The head |

A hand writes only code, tests, its own `plan.md`, and its commit messages. Where `docs/workflow.md` has the agent ask the human, add an entry to a record document, or mention something in its report:
- a hand follows "When a Hand Is Blocked" if it cannot continue;
- otherwise a hand continues and leaves a note for the head: a commit message ending in a blank line and then `Head-Note: <one line>`. One point per line, only what the head must act on: a point it continued past, an update `README.md` or a feature spec needs. No one reads a hand's final message;
- a head adds the entry to the record document.

A hand checks off a `plan.md` item in the commit that completes it. A run may end at any point, and a new hand resumes from the branch.

## Head Tasks
- **`plan <spec>`:** runs with the human. Propose one round of units: units that do not depend on each other; a unit that depends on another goes to a later round. Draft a `plan.md` for each in a file outside the worktree, with every test scenario concrete. Commit nothing until the human agrees. Then create each branch with `scripts/integrate --new-branch feature/<unit> <plan file>`, and record the units in the spec's Units of Work (leave Branch empty for a later round's unit). For a later round, propose the units from `develop`, the Units of Work, and the record documents.
- **`unblock <branch>`:** runs alone, in a worktree of that branch. Follow "When a Branch Has Stopped".
- **`wrap <spec>`:** runs alone, once every branch of the round is integrated. For each branch, collect its notes with `git log --format='%(trailers:key=Head-Note,valueonly)' <merge>^1..<merge>^2`, for each of its `Merge <branch> into develop` commits `<merge>` on the remote `develop`. Move them to the record documents and `README.md`, propose spec updates in `docs/surprise.md`, and add there the `(human)` items of `<merge>^2:plan.md` for the newest merge (see "Visual Checks"). Do not plan the next round. With nothing to record, commit `docs: wrap <spec>, nothing to record` with `--allow-empty`, so the task leaves a trace.

A task that runs alone never waits for an answer: what needs the human goes to `docs/surprise.md`, and the task ends.

What the head writes outside a `plan.md` (the record documents, the Units of Work list, and `README.md`) goes on a record branch, never on a hand's branch. Each task that writes it creates its own record branch with `scripts/integrate --new-branch head/<task>-<target>-<YYYYMMDD-HHMM>`, where `<target>` is the unit (`feature/login-form` → `login-form`) or the spec's file name without `.md`, for example `head/unblock-login-form-20261202-1530`. It switches its worktree to it, commits, and integrates it before it ends. A branch name is never reused. On a hand's branch the head changes only `plan.md`, and the code of a conflict it resolves.

## When a Hand Is Blocked
A hand does not guess and does not wait for an answer. It writes the reason under Blocked in its own `plan.md`, commits it, and stops. Other hands keep working.

Stop in this way when:
- the plan is ambiguous, seems wrong, or cannot be followed as written;
- the work needs a dependency that Libraries in `plan.md` does not list;
- verification still fails after two retries, whether the verify command or the integration command reports the failure;
- the integration command reports a conflict. Do not resolve it;
- the integration command fails for any other reason;
- Phase 4 of `docs/workflow.md` says to stop after the automatic verification of `develop` (see "When `develop` Breaks").

## When a Branch Has Stopped
The head reads the Blocked entry on that branch and does one of these:
- **The feature spec, `docs/decisions.md`, or a glossary answers it:** correct `plan.md`, clear the Blocked entry, and commit.
- **It is an integration conflict, and the intent of both changes is clear:** resolve the conflict on that branch, clear the Blocked entry, and commit.
- **Anything else:** add an entry to `docs/surprise.md` for the human, and leave the branch stopped.

## When `develop` Breaks
If the automatic verification of `develop` fails after an integration, the hand that integrated handles it as Phase 4 of `docs/workflow.md` says. The head does not do it for the hand, so a hand does not end its work before it has read the result.
- **The hand undid its integration:** the failure counts as a failed verification of that branch. Fix it on the branch and integrate again, within the two retries.
- **Phase 4 says to stop instead:** the hand writes the failure under Blocked, and stops. The head handles it as "When a Branch Has Stopped" says.

## Visual Checks
A visual check (Phase 3 of `docs/workflow.md`, and the VERIFY item of visual work in `plan.md`) needs a person looking at the running app, so a hand does not make it.
- The head marks such an item `(human)` in `plan.md`.
- The hand leaves a `(human)` item unchecked. For a hand, Phase 4 needs every other item checked off.
- In `wrap`, the head adds each `(human)` check of the round to `docs/surprise.md` as a check not yet possible, so that the human makes it.
