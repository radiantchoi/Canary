"""Tests of the domain exceptions and their responses."""

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.exceptions import InvalidTokenError, register_exception_handlers


def test_invalid_token_is_answered_with_401() -> None:
    """An invalid token becomes a 401 that asks for a Bearer token."""
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/protected")
    def protected() -> None:
        raise InvalidTokenError

    response = TestClient(app).get("/protected")

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or missing token"}
    assert response.headers["WWW-Authenticate"] == "Bearer"
