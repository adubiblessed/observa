from __future__ import annotations

from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from observa.server.model.accounts import Account
from observa.server.model.user import User


async def get_current_account_id(
    current_user: User,
    session: AsyncSession,
) -> UUID:
    """
    Resolve the account associated with the authenticated user.
    """

    result = await session.execute(
        select(Account.id).where(Account.user_id == current_user.id)
    )
    account_id = result.scalar_one_or_none()
    if account_id is not None:
        return account_id

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="User does not belong to an account",
    )
