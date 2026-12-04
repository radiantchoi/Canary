# Evolution
Entries only. See `docs/records.md` for when to add, move, or delete an entry and its format.

## Entries

### Enable the Pydantic plugin of mypy
- **Added:** 2026-12-05 (Source: `feature/readings-core`, Head-Note)
- **What:** Add `plugins = ["pydantic.mypy"]` to `[tool.mypy]` in `pyproject.toml`, and remove the `type: ignore[call-arg]` comments on `Settings()` calls.
- **Why deferred:** mypy reads `Settings()` as missing the required `token`, which comes from the environment. Every call carries `type: ignore[call-arg]` (`app/main.py`, `tests/core/test_config.py`). It works as it is, and changing the type checker's configuration is the human's call.
- **Revisit:** When the next round of Readings is planned, or when another `type: ignore` for the same reason appears.
- **On adoption:** `pyproject.toml` gets the plugin; the `type: ignore[call-arg]` comments and the comment explaining them go. The plugin ships with Pydantic, so no dependency changes.
