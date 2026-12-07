# Example: Paseo
How a head does the tool-dependent steps of `docs/roles.md` with Paseo. There is no separate launcher: making worktrees, starting agents, telling the head that a hand ended, and running a schedule are Paseo's own features. Only what both Paseo's CLI and its app support is used; no shell loop around it.

Written for Paseo 0.19.

## Requirements
The head and the hands work in one repository on one machine. Feature branches are never pushed, so the head reads a hand's branch from that local repository. A setup that runs agents in separate clones, in containers, or on other machines cannot use these roles as written.

## Setup
- The head works in the repository's main checkout: no worktree is made for it. The human starts a head there, and a schedule's `cwd` is that path.
- While a head runs, the main checkout is the head's: it switches to its record branch there. So the checkout has no changes when a head starts, which `scripts/integrate --new-branch head/…` checks, and nobody works on a branch in it meanwhile.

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
Send back the hand of a branch that an earlier head left. Its worktree is in `git worktree list`:
```json
list_agents       {"cwd": "<the hand's worktree>"}
send_agent_prompt {"agentId": "<from list_agents>", "notifyOnFinish": true, "prompt": "<what changed in plan.md>"}
```
Remove the worktree of an integrated unit. Archiving removes the worktree, keeps the branch, and closes the hand; a worktree with uncommitted changes is kept. *(Not run yet as a tool: seen with the CLI's `paseo workspace archive`.)*
```json
archive_workspace {"workspaceId": "<the hand's workspace>"}
```
Schedule the next head, to start once:
```json
create_schedule   {"name": "…", "cron": "* * * * *", "provider": "<provider>/<model>", "cwd": "<repository>",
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
- A hand takes the mode of the agent that started it. When the head and the hand have different providers, the call is refused unless `settings.modeId` is given.
- State the head's mode too. A head started by a schedule takes the mode of the head that made the schedule.
- A next head started with `create_agent` becomes a child of the head that started it and is archived with it. Started by a schedule, it has no parent.
- A hand in another workspace is not archived when its head is. A message to an archived agent revives it.
- A schedule starts its agent in `cwd` on whatever is checked out there, and makes no worktree. With the default `archiveOnFinish`, the agent is archived after its first turn.
