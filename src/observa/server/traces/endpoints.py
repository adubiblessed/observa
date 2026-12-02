"""Authenticated trace query routes."""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from observa.server.auth.dependencies import get_current_user
from observa.server.db.session import get_session
from observa.server.dependencies import get_storage
from observa.server.model.user import User
from observa.server.projects.services import get_accessible_projects, get_current_account_id
from observa.storage.duckdb.storage import DuckDBStorage

router = APIRouter(prefix="/v1/traces", tags=["traces"])


def _trace_response(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trace not found")
    start_ns = min(int(row["start_ns"]) for row in rows)
    end_ns = max(int(row["end_ns"]) for row in rows)
    spans: list[dict[str, Any]] = []
    services: set[str] = set()
    for row in rows:
        resource = row.get("resource_attributes") or {}
        service = resource.get("service.name") or row.get("name") or "default"
        services.add(str(service))
        span_start = int(row["start_ns"])
        span_end = int(row["end_ns"])
        span_status = "error" if str(row.get("status_code")) in {"2", "ERROR"} else "ok"
        spans.append(
            {
                "spanId": row["span_id"],
                "traceId": row["trace_id"],
                "parentSpanId": row.get("parent_span_id") or None,
                "service": str(service),
                "operation": row["name"],
                "kind": str(row.get("kind") or "internal"),
                "startTime": datetime.fromtimestamp(span_start / 1e9, tz=UTC).isoformat(),
                "durationMs": max(0.0, (span_end - span_start) / 1e6),
                "status": span_status,
                "attributes": row.get("attributes") or {},
                "events": [
                    {
                        "name": event.get("name", ""),
                        "timestamp": datetime.fromtimestamp(
                            int(event.get("time_unix_nano") or span_start) / 1e9,
                            tz=UTC,
                        ).isoformat(),
                        "attributes": event.get("attributes") or {},
                    }
                    for event in (row.get("events") or [])
                ],
            }
        )
    root = next((span for span in spans if not span["parentSpanId"]), spans[0])
    return {
        "id": rows[0]["trace_id"],
        "startTime": datetime.fromtimestamp(start_ns / 1e9, tz=UTC).isoformat(),
        "durationMs": max(0.0, (end_ns - start_ns) / 1e6),
        "services": sorted(services),
        "status": "error" if any(span["status"] == "error" for span in spans) else "ok",
        "spanCount": len(spans),
        "rootOperation": root["operation"],
        "rootService": root["service"],
        "spans": spans,
    }


async def _accessible_project_ids(user: User, session: AsyncSession) -> list[UUID]:
    account_id = await get_current_account_id(user, session)
    projects = await get_accessible_projects(account_id, session)
    return [project.id for project in projects]


@router.get("")
async def list_traces(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    storage: DuckDBStorage = Depends(get_storage),
) -> dict[str, Any]:
    project_ids = await _accessible_project_ids(current_user, session)
    groups, total = storage.reader.list_trace_spans(
        project_ids=project_ids, limit=limit, offset=offset
    )
    items = [_trace_response(rows) for rows in groups]
    return {"items": items, "total": total, "offset": offset, "limit": limit}


@router.get("/{trace_id}")
async def get_trace(
    trace_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    storage: DuckDBStorage = Depends(get_storage),
) -> dict[str, Any]:
    if not trace_id or len(trace_id) > 64:
        raise HTTPException(status_code=404, detail="Trace not found")
    project_ids = await _accessible_project_ids(current_user, session)
    rows = storage.reader.get_trace_spans(project_ids=project_ids, trace_id=trace_id)
    return _trace_response(rows)
