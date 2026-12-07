# Roles
This file applies only to an agent that was started with a role: **head** or **hand**. The role is given in the first lines of the start message (see "Starting"). If you were started without a role, ignore this file; `docs/workflow.md` applies to you as it is.

A role is not tied to a tool or a model. Which hands exist, and how many run at once, is decided outside the repository. How a head starts a hand, sends it a message, learns that it ended, removes its worktree, and schedules the next head depends on the tool that runs the agents: it is in the `orchestration/` folder.

Each hand works in its own worktree of its unit's branch, which stays until the unit is integrated. A head works in the worktree kept for heads, never in a hand's: it reads a branch with git (`git show <branch>:plan.md`, `git diff origin/develop...<branch>`) and acts on it by name. Feature branches are never pushed, because only the integration command sends work to the remote.

Like `docs/workflow.md`, this file is shared by every project and is replaced as a whole when the template changes. Do not edit it in a project.

## Who Does What
- **Human:** designs and decides, talks only with the head, and releases: opens, reviews, and merges the pull request from `develop` to `main`.
- **Head:** judges. One head lives for one round: it plans the round's units, starts a hand on each, reviews each result, integrates what it approves, handles what stopped, and records (see "A Round"). Dividing a spec into units is another head's task (see "Splitting a Spec"). A head runs the commands that carry out its judgment, and does not implement.
- **Hand:** implements one unit of work on its feature branch, exactly as its `plan.md` says, through Phase 3 of `docs/workflow.md`, and stops. It does not integrate: Phase 4 is the head's.

## Starting
The start message begins with these lines:
```text
Role: hand
Branch: feature/<unit>
```
```text
Role: head
Task: split docs/features/<Feature>.md | round docs/features/<Feature>.md
Mode: overnight
```
The `Mode:` line is left out for the normal mode (see "Modes"). A hand whose checked-out branch is not the one named stops without changing anything.

## Modes
The mode decides who answers a head's question. Nothing else differs.
- **Normal:** the head asks the human and waits. The human reviews each step of the plan.
- **Overnight:** the head decides as it would have recommended, and goes on toward the spec's goal as far as it can be implemented. It never waits for an answer.
  - It records each such decision under `## Provisional` in `docs/decisions.md`.
  - What the documents leave to the human is not decided this way: a change to the architecture, to a feature spec, to an entry under `## Entries`, or to a lint rule, and every visual check. It goes to `docs/surprise.md`, and the work that needs it waits.
  - The record documents are its report; it leaves no other.

Below, "a question for the human" means: ask in normal mode, decide or record as above in overnight mode.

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
- otherwise a hand continues and leaves a note for the head: a commit message ending in a blank line and then `Head-Note: <one line>`. One point per line, only what the head must act on: a point it continued past, an update `README.md` or a feature spec needs;
- a head treats it as a question for the human, or adds the entry to the record document.

What the head writes outside a `plan.md` goes on a record branch, never on a hand's branch. A head's first step is to create that branch with `scripts/integrate --new-branch head/<task>-<target>-<YYYYMMDD-HHMM>`, where `<target>` is the spec's file name without `.md`, for example `head/round-Login-20261207-1530`. The command creates it from the latest remote `develop`, and refuses if the head's worktree has any change: such a change is not the head's. A head that is refused ends without changing anything, without a record, and without starting the next head, in either mode. Otherwise it switches its worktree to the branch (`git switch`), commits there, and integrates it before it ends. A branch name is never reused.

On a hand's branch the head changes only `plan.md`, from its own worktree: `git show <branch>:plan.md > <file>`, change the file, then `scripts/integrate --plan <branch> <file>`.

## Splitting a Spec
`split <spec>` is one head's whole task. Divide the spec into units of work and record them in its Units of Work: one row per unit, numbered in the order to build them, with After naming the units that must be integrated first. Leave Branch empty. Do not plan a unit or start a hand. Integrate the record branch, then end as "Ending" says.

## A Round
`round <spec>` is one head's whole life. It does not go on to a second round.
1. **Plan:** take the units that are not integrated and whose After units all are. Write a `plan.md` for each in a file outside the worktree, with every test scenario concrete. The units and the scenarios are a question for the human: in normal mode, commit nothing until the human agrees. Create each branch with `scripts/integrate --new-branch feature/<unit> <plan file>` and record it in the Units of Work. A unit that already has a branch keeps it: correct its `plan.md` if an answer from the human changes it.
   - When the human changed a decision or does not want a change that was made, plan units that apply it: start from the entry's Context, and find what it affected in the git history.
2. **Hands:** start a hand on each branch. A branch that already has a hand's worktree keeps that hand: send it back instead of starting another. Hands run at once where their units do not overlap; one after another also works.
3. **When a hand ends,** read its branch. Do not go by its last message.
   - Every item but the `(human)` ones is checked, and Blocked is empty: see "Review".
   - Blocked has an entry: see "When a Branch Has Stopped".
   - Neither: send the hand back once with no change. If it ends so again, add an entry to `docs/surprise.md` with its last message, and leave the branch.
4. **Wrap,** when every branch of the round is integrated or left for the human. For each integrated branch, collect its notes with `git log --format='%(trailers:key=Head-Note,valueonly)' <merge>^1..<merge>^2`, for each of its `Merge <branch> into develop` commits `<merge>` on the remote `develop`. Move them to the record documents and `README.md`, propose spec updates in `docs/surprise.md`, and add there the `(human)` items of `<merge>^2:plan.md` for the newest merge (see "Visual Checks"). Integrate the record branch.
5. **End:** see "Ending".

## Review
Review a unit when its hand ends, before it is integrated, and only that unit. Read in this order: the feature spec, the branch's `plan.md`, `git diff origin/develop...<branch>`. Check that:
- every item of the plan is implemented;
- nothing outside the plan changed;
- the tests are the plan's scenarios, none weakened or missing;
- no lint rule is relaxed, and no comment silences one;
- no dependency was added that Libraries does not list;
- the directory structure and the design patterns are unchanged.

Do not run the tests again: the integration command runs them. Do not judge code style: the linter decides it.
- **Approve:** run `scripts/integrate <branch>`. Integrating is the approval: nothing unapproved reaches `develop`. Then see "After Integrating".
- **Reject:** add the items to fix to the branch's `plan.md`, and send the hand back.

A unit that failed 3 times in a row is not sent back again: add an entry to `docs/surprise.md`, and leave the branch.

## After Integrating
- **The command reports a conflict:** if the intent of both changes is clear, add an item to the plan that says how to resolve it, with the hand merging the latest remote `develop` into its branch, and send the hand back. Otherwise it is a question for the human.
  - If an integration of the branch was reverted before (`develop` has a `Revert "Merge <branch> into develop"` commit), do neither: merging `develop` into such a branch undoes the unit's own changes there. Add an entry to `docs/surprise.md`, and leave the branch.
- **The command reports a failed verification:** add the failure to the plan as an item to fix, and send the hand back.
- **The command fails for any other reason:** add an entry to `docs/surprise.md`, and leave the branch.
- **The command succeeds:** wait for the automatic verification of `develop` and read its result, as Phase 4 of `docs/workflow.md` says.
  - It passes: remove the hand's worktree.
  - The failure is in what the unit touches: undo the integration with `scripts/integrate --revert <branch>`, add the failure to the plan, and send the hand back.
  - Otherwise, or if the result does not arrive in time: do not undo it. Add an entry to `docs/surprise.md`.

## Ending
A head's last act is to start the next head, unless one of these holds:
- every unit of the spec is integrated;
- only what needs the human is left;
- the same unit failed 3 times in a row;
- a limit of time or usage is reached.

The next head must not depend on this one. Schedule it to start once, with the start lines `Role: head`, `Task: round <spec>`, and this head's `Mode:` line if it has one. Then end.

## Hands
- At every start and every follow-up message, first take `plan.md` from the branch: `git restore --staged --worktree plan.md`. The head may have changed it.
- Check off a `plan.md` item in the commit that completes it.
- The work is done when every item but the `(human)` ones is checked and the verify command passes. Then stop.

## When a Hand Is Blocked
A hand does not guess and does not wait for an answer. It writes the reason under Blocked in its own `plan.md`, commits it, and stops. Other hands keep working.

Stop in this way when:
- the plan is ambiguous, seems wrong, or cannot be followed as written;
- the work needs a dependency that Libraries in `plan.md` does not list;
- verification still fails after two retries.

## When a Branch Has Stopped
The head reads the Blocked entry on that branch and does one of these:
- **The feature spec, `docs/decisions.md`, or a glossary answers it:** correct `plan.md`, clear the Blocked entry, and send the hand back.
- **Anything else:** it is a question for the human. With the answer, do the same; without one, leave the branch stopped.

## Visual Checks
A visual check (Phase 3 of `docs/workflow.md`, and the VERIFY item of visual work in `plan.md`) needs a person looking at the running app, so a hand does not make it.
- The head marks such an item `(human)` in `plan.md`.
- The hand leaves a `(human)` item unchecked.
- In the wrap, the head adds each `(human)` check of the round to `docs/surprise.md` as a check not yet possible, so that the human makes it.
