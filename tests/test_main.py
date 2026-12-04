"""Tests of the application entry point."""

import sqlite3
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.exceptions import InvalidTokenError
from app.main import app


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Remove the settings' variables and leave any `.env` of the machine behind."""
    monkeypatch.delenv("CANARY_TOKEN", raising=False)
    monkeypatch.delenv("CANARY_DATABASE_PATH", raising=False)
    monkeypatch.chdir(tmp_path)


def test_app_is_created() -> None:
    """The application object exists and carries the project's name."""
    assert isinstance(app, FastAPI)
    assert app.title == "Canary"


def test_startup_creates_the_database(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Starting the server creates the database file with its table."""
    database_path = tmp_path / "canary.sqlite3"
    monkeypatch.setenv("CANARY_TOKEN", "secret-token")
    monkeypatch.setenv("CANARY_DATABASE_PATH", str(database_path))

    with TestClient(app):
        assert app.state.settings.token == "secret-token"

    assert database_path.exists()
    connection = sqlite3.connect(database_path)
    tables = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    ).fetchall()
    connection.close()
    assert ("readings",) in tables


def test_startup_without_token_fails() -> None:
    """Without a token, the server does not start."""
    with pytest.raises(ValidationError), TestClient(app):
        pass


def test_invalid_token_handler_is_registered() -> None:
    """The app answers `InvalidTokenError` with its own handler."""
    assert InvalidTokenError in app.exception_handlers
