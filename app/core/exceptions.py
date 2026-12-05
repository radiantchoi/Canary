"""Domain exceptions and the HTTP responses they become."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class InvalidTokenError(Exception):
    """The request carries no token, or not the expected one."""


def _invalid_token_response(request: Request, error: Exception) -> JSONResponse:
    """Answer an invalid token with 401 and ask for a Bearer token."""
    return JSONResponse(
        status_code=401,
        content={"detail": "Invalid or missing token"},
        headers={"WWW-Authenticate": "Bearer"},
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Turn the domain exceptions into HTTP responses.

    Args:
        app: The application to register the handlers on.
    """
    app.add_exception_handler(InvalidTokenError, _invalid_token_response)
