# Readings mypy Plugin Implementation Plan

## 1. Goal & Context
- **Goal:** Turn on mypy's Pydantic plugin, and remove the `type: ignore[call-arg]` comments it makes unnecessary.
- **Branch:** `feature/readings-mypy-plugin`
- **Scope:** `pyproject.toml`, `app/main.py`, `tests/core/test_config.py`.
- **Out of Scope:** Any other change to the mypy, Ruff, or pytest settings. Any change of behavior.
- **References:**
  - `docs/decisions.md`: "mypy runs with the Pydantic plugin"

## 2. Technical Decisions
- **Architecture:** No change.
- **Libraries:** None. The plugin ships with Pydantic; `pyproject.toml`'s dependencies and `uv.lock` do not change.
- **Data Model:** None.

## 3. Todo List

### T1: Turn on the plugin (exempt: configuration)
- [ ] **T1.1 CHANGE:**
  - In `pyproject.toml`, add the line `plugins = ["pydantic.mypy"]` under `[tool.mypy]`, right after `strict = true`.
  - In `app/main.py`, remove `  # type: ignore[call-arg]` from the `Settings()` call, and remove the comment line above it, `# The token comes from the environment, which mypy cannot see.`
  - In `tests/core/test_config.py`, remove every `  # type: ignore[call-arg]`, and remove the two comment lines that explain them (`# mypy cannot see that \`token\` comes from the environment, so each \`Settings()\`` and `# call below carries \`type: ignore[call-arg]\`.`) with the blank line that follows them, so that one blank line pair stays between the imports and the fixture.
- [ ] **T1.2 VERIFY:** `grep -rn "type: ignore" app tests tools` prints nothing; `uv run mypy` reports no issues; `git diff --stat origin/develop -- uv.lock pyproject.toml` shows no change to `uv.lock`, and only the one added line in `pyproject.toml`; `scripts/verify` passes.

## 4. Definition of Done
- [ ] mypy runs with the Pydantic plugin, and no `type: ignore` is left in the code.
- [ ] The verify command passes

## 5. Blocked
Leave this section empty when writing the plan. An implementer that stops instead of guessing adds an entry in the form below. Whoever resolves the entry deletes it.
```markdown
- **Stopped at:** [Task item, e.g. T1.2]
- **Reason:** [What is unclear, missing, or failing; for a failed command, the command and its output]
- **Needs:** [The answer or change that would let the work continue]
```
