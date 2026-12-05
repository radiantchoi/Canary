"""Settings read from environment variables and an optional `.env` file."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """The server's settings.

    Attributes:
        token: The token `POST /api/readings` accepts. Required and not empty.
        database_path: Path of the SQLite file.
    """

    model_config = SettingsConfigDict(env_prefix="CANARY_", env_file=".env")

    token: str = Field(min_length=1)
    database_path: str = "canary.sqlite3"
