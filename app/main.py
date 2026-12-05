"""Entry point of the Canary server."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import Settings
from app.core.database import connect, create_schema
from app.core.exceptions import register_exception_handlers
from app.features.readings.router import router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Read the settings and make sure the database has its table.

    Args:
        app: The application being started.

    Yields:
        Nothing; the server runs while the context is open.
    """
    settings = Settings()
    app.state.settings = settings
    # Blocking here is harmless: no request is served before startup ends.
    connection = connect(settings.database_path)
    try:
        create_schema(connection)
    finally:
        connection.close()
    yield


app = FastAPI(title="Canary", lifespan=lifespan)
register_exception_handlers(app)
app.include_router(router)
