"""App-startup hooks.

Run once when lifespan enters. Idempotent; failures abort boot.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncEngine

import structlog

from observa.config.settings import BaseAppSettings

log = structlog.get_logger(__name__)


async def on_startup(settings: BaseAppSettings, engine: AsyncEngine) -> None:
    # AsyncEngine exposes begin() for a single round-trip connectivity check.
    # This supports either configured backend (SQLite in dev, Postgres in prod).
    async with engine.begin() as conn:
        await conn.exec_driver_sql("SELECT 1")
    log.info("database.ok", backend=settings.DATABASE_BACKEND.value)
