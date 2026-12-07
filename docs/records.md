# Record Formats
When to write to each record document, and the format of its entries. Read this file before you write to a record document; otherwise you do not need it.
Like `docs/workflow.md`, this file is shared by every project and is replaced as a whole when the template changes. Do not edit it in a project.

## Decisions
`docs/decisions.md` has two sections:
- `## Entries`: decisions made by the human. Follow them, and do not reverse them without permission. Add an entry only after the human decides.
- `## Provisional`: decisions a head made in overnight mode (see `docs/roles.md`), waiting for the human. Follow them until the human changes them. When the human confirms or changes an entry, move it to `## Entries`.

Put the newest entry first. Unresolved questions belong in `surprise.md`, and deferred improvements in `evolution.md`.
```markdown
### [YYYY-MM-DD] [Decision title]
- **Decision:** [What was decided]
- **Reason:** [Why]
- **Context:** [Where the decision came up: spec, unit of work, or plan item]
- **Alternatives:** [Options considered and rejected] *(delete if none)*
- **Verified:** [How it was checked: commands, tool and OS versions, date] *(delete if not applicable)*
```

## Surprises
`docs/surprise.md` is a temporary list of what cannot be resolved without outside input: decisions waiting on the human, departures from an existing pattern that the human has not accepted, undefined terms, and checks that cannot be run yet (an unreleased tool, an unavailable device or state).
If an experiment or a build can settle an item now, run it and record the outcome in `decisions.md` instead of adding an entry.

Agents add entries. When the human resolves an entry, move it and delete it there:
- Decided or verified → `decisions.md`
- Term defined → `glossary.md`
- Idea for later → `evolution.md`
- Question no longer applies → delete

Never keep resolved notes, to-dos, or entries that duplicate `decisions.md` or `evolution.md`.
```markdown
### [YYYY-MM-DD] [Short title]
- **Type:** Decision needed | Pattern deviation | Undefined term | Check not yet possible
- **Context:** [Where it came up: file, plan item, or spec]
- **Details:** [What is unclear, or how the work differs from the existing pattern]
- **Pending:** [What is still undecided or unverified]
- **Options:** [Possible choices, with the agent's recommendation] *(delete if none)*
- **Revisit:** [When to look at it again]
```

## Evolution
`docs/evolution.md` holds improvements deliberately not done yet. They are not part of the current plan; unresolved questions that block current work belong in `surprise.md`.
Record out-of-scope follow-ups there instead of implementing them. Moving an entry into `plan.md` requires the human's approval.
When an entry is scheduled, move it to `plan.md`; when it is adopted or rejected, record the outcome in `decisions.md`. Either way, delete it there.
```markdown
### [Title]
- **Added:** [YYYY-MM-DD] (Source: [plan item, spec, surprise entry, or review])
- **What:** [The improvement]
- **Why deferred:** [Why it is not done now]
- **Revisit:** [When to look at it again]
- **On adoption:** [What changes if it is adopted]
```

## Glossary
`docs/glossary.md` holds the domain terms used in this project. Use one term for one concept in code, specs, and messages.
Add a term only after the human defines it, usually from `surprise.md`. Add one row per term to the table:
- **Term:** the term used in specs and messages
- **Definition:** what the term means in this project
- **Code name:** the identifier or path used in code
- **Avoid:** synonyms not to use
