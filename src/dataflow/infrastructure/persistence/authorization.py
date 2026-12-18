"""Workspace membership lookup."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncSession

from dataflow.application.authorization import MembershipRepository
from dataflow.domain.access import Role
from dataflow.infrastructure.persistence.database import get_session_factory
from dataflow.infrastructure.persistence.schema import memberships


class PostgresMemberships:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def role(self, user_id: UUID, workspace_id: UUID) -> Role | None:
        value = await self.session.scalar(
            sa.select(memberships.c.role).where(
                memberships.c.user_id == user_id, memberships.c.workspace_id == workspace_id
            )
        )
        return Role(value) if value is not None else None


@asynccontextmanager
async def membership_transaction() -> AsyncIterator[MembershipRepository]:
    async with get_session_factory()() as session, session.begin():
        yield PostgresMemberships(session)
