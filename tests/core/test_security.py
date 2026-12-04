"""Tests of the token check."""

import pytest

from app.core.exceptions import InvalidTokenError
from app.core.security import check_token

EXPECTED_TOKEN = "secret-token"


def test_matching_bearer_token_is_accepted() -> None:
    """The exact `Bearer <token>` header passes without raising."""
    check_token("Bearer secret-token", EXPECTED_TOKEN)


@pytest.mark.parametrize(
    "authorization",
    [
        None,
        "",
        "Bearer wrong-token",
        "secret-token",
        "bearer secret-token",
        "Bearer secret-token ",
        "Bearer 비밀",
    ],
    ids=[
        "missing",
        "empty",
        "wrong token",
        "no scheme",
        "lowercase scheme",
        "trailing space",
        "non-ascii",
    ],
)
def test_other_headers_are_rejected(authorization: str | None) -> None:
    """Anything but the exact header raises `InvalidTokenError`."""
    with pytest.raises(InvalidTokenError):
        check_token(authorization, EXPECTED_TOKEN)
