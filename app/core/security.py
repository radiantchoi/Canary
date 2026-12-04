"""The Bearer token check."""

import secrets

from app.core.exceptions import InvalidTokenError


def check_token(authorization: str | None, expected_token: str) -> None:
    """Accept only the exact header `Bearer <expected_token>`.

    The comparison takes the same time whatever the header holds, so the
    token cannot be guessed from response times.

    Args:
        authorization: The value of the `Authorization` header, if any.
        expected_token: The token the server accepts.

    Raises:
        InvalidTokenError: The header is missing or does not match.
    """
    if authorization is None:
        raise InvalidTokenError
    expected = f"Bearer {expected_token}".encode()
    if not secrets.compare_digest(authorization.encode(), expected):
        raise InvalidTokenError
