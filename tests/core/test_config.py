"""Tests of the settings."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings

# mypy cannot see that `token` comes from the environment, so each `Settings()`
# call below carries `type: ignore[call-arg]`.


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Remove the settings' variables and leave any `.env` of the machine behind."""
    monkeypatch.delenv("CANARY_TOKEN", raising=False)
    monkeypatch.delenv("CANARY_DATABASE_PATH", raising=False)
    monkeypatch.chdir(tmp_path)


def test_database_path_has_a_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without a database path, the file sits in the folder the server starts in."""
    monkeypatch.setenv("CANARY_TOKEN", "secret-token")

    settings = Settings()  # type: ignore[call-arg]

    assert settings.token == "secret-token"
    assert settings.database_path == "canary.sqlite3"


def test_database_path_comes_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The database path is read from `CANARY_DATABASE_PATH`."""
    monkeypatch.setenv("CANARY_TOKEN", "secret-token")
    monkeypatch.setenv("CANARY_DATABASE_PATH", "/var/lib/canary/data.sqlite3")

    assert Settings().database_path == "/var/lib/canary/data.sqlite3"  # type: ignore[call-arg]


def test_missing_token_is_rejected() -> None:
    """Without a token, the settings cannot be created."""
    with pytest.raises(ValidationError):
        Settings()  # type: ignore[call-arg]


def test_empty_token_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """An empty token counts as no token."""
    monkeypatch.setenv("CANARY_TOKEN", "")

    with pytest.raises(ValidationError):
        Settings()  # type: ignore[call-arg]


def test_token_is_read_from_dotenv(tmp_path: Path) -> None:
    """A `.env` file in the current folder is read too."""
    (tmp_path / ".env").write_text("CANARY_TOKEN=from-dotenv\n")

    assert Settings().token == "from-dotenv"  # type: ignore[call-arg]
