"""Authenticated recent telemetry event route."""

from datetime import UTC, datetime
import hashlib
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from observa.server.auth.dependencies import get_current_user
from observa.server.db.session import get_session
from observa.server.dependencies import get_storage
from observa.server.model.user import User
from observa.server.projects.services import get_accessible_projects, get_current_account_id
from observa.storage.duckdb.storage import DuckDBStorage

router = APIRouter(prefix="/v1/events", tags=["events"])


@router.get("")
async def list_events(
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    storage: DuckDBStorage = Depends(get_storage),
) -> list[dict[str, Any]]:
    account_id = await get_current_account_id(current_user, session)
    projects = await get_accessible_projects(account_id, session)
    rows = storage.reader.search_logs(
        project_ids=[project.id for project in projects], query=None, limit=limit
    )
    return [
        {
            "id": hashlib.sha1(
                f"{row['project_id']}|{row['ts_ns']}|{row['body']}".encode()
            ).hexdigest()[:16],
            "timestamp": datetime.fromtimestamp(row["ts_ns"] / 1e9, tz=UTC).isoformat(),
            "type": "log",
            "message": row["body"] or "Telemetry received",
            "detail": str(row.get("resource_attributes") or {}),
            "actor": row.get("stream") or "default",
        }
        for row in rows
    ]
