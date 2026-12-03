"""Tests of the application entry point."""

from fastapi import FastAPI

from app.main import app


def test_app_is_created() -> None:
    """The application object exists and carries the project's name."""
    assert isinstance(app, FastAPI)
    assert app.title == "Canary"
