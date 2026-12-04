"""Dependencies injected into the readings router."""

import sqlite3
import time
from collections.abc import Iterator
from typing import Annotated, cast

from fastapi import Depends, Request

from app.core.config import Settings
from app.core.database import connect
from app.core.security import check_token


def get_settings(request: Request) -> Settings:
    """Give the settings the server was started with.

    Args:
        request: The request being served.

    Returns:
        The settings stored on the application at startup.
    """
    return cast("Settings", request.app.state.settings)


def get_connection(
    settings: Annotated[Settings, Depends(get_settings)],
) -> Iterator[sqlite3.Connection]:
    """Open one connection for the request and close it after.

    Args:
        settings: The server's settings.

    Yields:
        The open connection.
    """
    connection = connect(settings.database_path)
    try:
        yield connection
    finally:
        connection.close()


def require_token(
    request: Request, settings: Annotated[Settings, Depends(get_settings)]
) -> None:
    """Check the `Authorization` header against the settings' token.

    Args:
        request: The request being served.
        settings: The server's settings.

    Raises:
        InvalidTokenError: The header is missing or does not match.
    """
    check_token(request.headers.get("Authorization"), settings.token)


def get_now() -> int:
    """Give the server's time in unix seconds."""
    return int(time.time())
