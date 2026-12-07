# Example: Paseo
How a head does the tool-dependent steps of `docs/roles.md` with Paseo. There is no separate launcher: making worktrees, starting agents, telling the head that a hand ended, and running a schedule are Paseo's own features. Only what both Paseo's CLI and its app support is used; no shell loop around it.

The calls below passed on 2026-12-07 with Paseo 0.19.1, a Codex head, and a Mistral Vibe hand, except where marked. See "검증 상태" in `README.md` of this folder for what was and was not run.

## Requirements
The head and the hands work in one repository on one machine. Feature branches are never pushed, so the head reads a hand's branch from that local repository. A setup that runs agents in separate clones, in containers, or on other machines cannot use these roles as written.

## Setup
- Make the worktree kept for heads once: `git worktree add --detach <path> origin/develop`. The human starts a head there, and a schedule's `cwd` is that path. *(Not run: schedules were tried only with the repository's main checkout as `cwd`.)*

## Calls
Start a hand on a branch that `scripts/integrate --new-branch` created:
```json
create_workspace  {"isolation": "worktree", "mode": "checkout-branch", "branch": "feature/<unit>", "path": "<repository>"}
create_agent      {"title": "…", "provider": "<provider>/<model>", "workspaceId": "<from create_workspace>",
                   "settings": {"modeId": "<the hand's mode>"}, "notifyOnFinish": true,
                   "initialPrompt": "Role: hand\nBranch: feature/<unit>"}
```
Send a hand back:
```json
send_agent_prompt {"agentId": "<hand>", "notifyOnFinish": true, "prompt": "<what changed in plan.md>"}
```
Send back the hand of a branch that an earlier head left *(passed on 2026-12-07 with Paseo 0.19.3)*. Its worktree is in `git worktree list`:
```json
list_agents       {"cwd": "<the hand's worktree>"}
send_agent_prompt {"agentId": "<from list_agents>", "notifyOnFinish": true, "prompt": "<what changed in plan.md>"}
```
Remove the worktree of an integrated unit *(the tool itself was not run. On 2026-12-07 `paseo workspace archive <workspace>` of Paseo 0.19.3 removed the worktree, kept the branch, and closed the hand; `paseo workspace archive --help` says a worktree with uncommitted changes is kept)*:
```json
archive_workspace {"workspaceId": "<the hand's workspace>"}
```
Schedule the next head, to start once:
```json
create_schedule   {"name": "…", "cron": "* * * * *", "provider": "<provider>/<model>", "cwd": "<the heads' worktree>",
                   "maxRuns": 1, "archiveOnFinish": false,
                   "prompt": "Role: head\nTask: round docs/features/<Feature>.md"}
```
End the prompt with `\nMode: overnight` when this head has that line.

## What to Know
- With `notifyOnFinish`, Paseo wakes the head when the hand ends, and the notice carries the hand's last message. The head still reads the branch.
- Paseo makes the worktree at `~/.paseo/worktrees/<id>/<branch>`.
- `create_workspace` on a branch that already has a worktree is not refused: Paseo makes a new branch `<branch>-1` in a new worktree. For such a branch, send its hand a message instead.
- The notice goes to the agent that sent the message. The head that started the hand is not woken.
- Write the provider as `provider/model`.
- A hand takes the mode of the agent that started it. When the head and the hand have different providers, the call is refused unless `settings.modeId` is given. Mistral Vibe's mode IDs: `ask`, `accept-edits`, `smart-approve`, `auto-approve`; the hand of the trials ran in `auto-approve`.
- State the head's mode too. A Codex started from the CLI without a mode showed `full-access` (no sandbox); one started by a schedule on 2026-12-06 showed `auto`. A head started by a schedule takes the mode of the head that made the schedule.
- A next head started with `create_agent` becomes a child of the head that started it and is archived with it. Started by a schedule, it has no parent.
- A hand in another workspace is not archived when its head is. A message to an archived agent revives it.
- A schedule starts its agent in `cwd` on whatever is checked out there, and makes no worktree. With the default `archiveOnFinish`, the agent is archived after its first turn.
