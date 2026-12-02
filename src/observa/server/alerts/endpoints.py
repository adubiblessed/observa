"""Authenticated alert rule and incident query routes."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from observa.server.auth.dependencies import get_current_user
from observa.server.db.session import get_session
from observa.server.model.alerts import Alert
from observa.server.model.user import User
from observa.server.projects.services import get_accessible_projects, get_current_account_id

router = APIRouter(prefix="/v1/alerts", tags=["alerts"])


@router.get("")
async def list_alerts(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, list[dict[str, Any]]]:
    account_id = await get_current_account_id(current_user, session)
    projects = await get_accessible_projects(account_id, session)
    project_names = {project.id: project.name for project in projects}
    project_ids: list[UUID] = list(project_names)
    if not project_ids:
        return {"incidents": [], "rules": []}

    result = await session.execute(
        select(Alert)
        .where(Alert.project_id.in_(project_ids))
        .order_by(Alert.created_at.desc())
    )
    alerts = list(result.scalars().all())
    rules = [
        {
            "id": str(alert.id),
            "name": alert.name,
            "condition": f"{alert.query} {alert.condition.value} {alert.threshold:g}",
            "expr": alert.query,
            "frequency": f"{alert.duration}s",
            "channels": [],
            "status": alert.status.value.lower(),
            "severity": alert.severity.value.lower(),
        }
        for alert in alerts
    ]
    # The schema currently has alert rules but no incident history table.
    return {"incidents": [], "rules": rules}
