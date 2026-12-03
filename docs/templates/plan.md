# [Unit of Work] Implementation Plan

## 1. Goal & Context
- **Goal:** [One sentence describing what this branch achieves]
- **Branch:** [feature/unit-of-work] *(one unit of work, created from `develop`)*
- **Scope:** [What this work covers]
- **Out of Scope:** [What this work does not cover]
- **References:**
  - Spec: `docs/features/[FeatureName].md`
  - [Related documents, design files, issues]

## 2. Technical Decisions
- **Architecture:** [e.g. MVVM, Repository pattern]
- **Libraries:** [Dependencies this work may add, replace, or upgrade, with versions; "None" if there are none. This is the allow-list: no other dependency change is permitted on this branch.]
- **Data Model:** [Summary of data structure changes]

## 3. Todo List
Use the task format that matches the kind of work. Check off each item when it is done.
Whoever writes the plan (the head, when roles are used) specifies each test scenario concretely: the starting state or input, the action, and the expected result. The implementer does not choose what to test.

### T1: [Behavior change, e.g. validate email input]
- [ ] **T1.1 TEST:** [Test scenario: given, when, then] (Red)
- [ ] **T1.2 IMPL:** [Implementation summary] (Green)
- [ ] **T1.3 REFACTOR:** [Improvement point; omit if none]

### T2: [Visual work, e.g. login screen layout]
- [ ] **T2.1 IMPL:** [What to build]
- [ ] **T2.2 VERIFY:** [What to check by running the app] *(when roles are used, mark it `(human)`: a hand does not make visual checks)*

### T3: [Exempt work, e.g. docs, config, structural change]
- [ ] **T3.1 CHANGE:** [What to change]
- [ ] **T3.2 VERIFY:** [Existing tests pass]

## 4. Definition of Done
- [ ] [User-visible outcome, e.g. a user can sign in with email]
- [ ] The verify command passes

## 5. Blocked
Leave this section empty when writing the plan. An implementer that stops instead of guessing adds an entry in the form below. Whoever resolves the entry deletes it.
```markdown
- **Stopped at:** [Task item, e.g. T1.2]
- **Reason:** [What is unclear, missing, or failing; for a failed command, the command and its output]
- **Needs:** [The answer or change that would let the work continue]
```
