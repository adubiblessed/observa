"""Account-wide credential listing consumed by the settings UI."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from observa.server.auth.dependencies import get_current_user
from observa.server.db.session import get_session
from observa.server.model.projectingestionkey import ProjectIngestionKey, ProjectKeyStatus
from observa.server.model.user import User
from observa.server.projects.services import get_accessible_projects, get_current_account_id

router = APIRouter(prefix="/v1/credentials", tags=["credentials"])


@router.get("")
async def list_account_credentials(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    account_id = await get_current_account_id(current_user, session)
    projects = await get_accessible_projects(account_id, session)
    project_ids = [project.id for project in projects]
    if not project_ids:
        return {"items": [], "total": 0, "offset": offset, "limit": limit}

    result = await session.execute(
        select(ProjectIngestionKey)
        .where(
            ProjectIngestionKey.project_id.in_(project_ids),
            ProjectIngestionKey.deleted_at.is_(None),
        )
        .order_by(ProjectIngestionKey.created_at.desc())
    )
    credentials = list(result.scalars().all())
    items = [
        {
            "id": str(credential.id),
            "name": credential.name or "Ingestion key",
            "keyId": f"obs_live_{credential.key_prefix}",
            "type": "ingestion",
            "status": "revoked"
            if credential.revoked_at is not None
            or credential.status != ProjectKeyStatus.ACTIVE
            else "active",
            "createdAt": credential.created_at.isoformat(),
            "lastUsedAt": credential.last_used_at.isoformat()
            if credential.last_used_at
            else None,
        }
        for credential in credentials[offset : offset + limit]
    ]
    return {
        "items": items,
        "total": len(credentials),
        "offset": offset,
        "limit": limit,
    }
