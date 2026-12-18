"""PostgreSQL workspace repository."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from dataflow.application.workspaces import WorkspaceRepository
from dataflow.domain.access import Role
from dataflow.domain.errors import Conflict
from dataflow.domain.workspace import Membership, Page, Workspace
from dataflow.infrastructure.persistence.audit import PostgresAuditWriter
from dataflow.infrastructure.persistence.database import get_session_factory
from dataflow.infrastructure.persistence.schema import memberships, users, workspaces


class PostgresWorkspaces(PostgresAuditWriter):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, user_id: UUID, name: str) -> Workspace:
        workspace_id = uuid4()
        row = (
            (
                await self.session.execute(
                    workspaces.insert().values(id=workspace_id, name=name).returning(workspaces)
                )
            )
            .mappings()
            .one()
        )
        await self.session.execute(
            memberships.insert().values(
                id=uuid4(), workspace_id=workspace_id, user_id=user_id, role=Role.OWNER.value
            )
        )
        return Workspace(row["id"], row["name"], row["created_at"])

    async def list_for(self, user_id: UUID, limit: int, offset: int) -> Page[Workspace]:
        base = sa.select(workspaces).join(memberships).where(memberships.c.user_id == user_id)
        total = await self.session.scalar(sa.select(sa.func.count()).select_from(base.subquery()))
        rows = (
            await self.session.execute(
                base.order_by(workspaces.c.created_at.desc(), workspaces.c.id)
                .limit(limit)
                .offset(offset)
            )
        ).mappings()
        return Page(
            tuple(Workspace(row["id"], row["name"], row["created_at"]) for row in rows),
            total or 0,
            limit,
            offset,
        )

    async def members(self, workspace_id: UUID, limit: int, offset: int) -> Page[Membership]:
        base = sa.select(memberships).where(memberships.c.workspace_id == workspace_id)
        total = await self.session.scalar(sa.select(sa.func.count()).select_from(base.subquery()))
        rows = (
            await self.session.execute(base.order_by(memberships.c.id).limit(limit).offset(offset))
        ).mappings()
        return Page(
            tuple(Membership(row["id"], row["user_id"], Role(row["role"])) for row in rows),
            total or 0,
            limit,
            offset,
        )

    async def add_member(self, workspace_id: UUID, email: str, role: Role) -> Membership | None:
        user_id = await self.session.scalar(sa.select(users.c.id).where(users.c.email == email))
        if user_id is None:
            return None
        row = (
            (
                await self.session.execute(
                    insert(memberships)
                    .values(id=uuid4(), workspace_id=workspace_id, user_id=user_id, role=role.value)
                    .on_conflict_do_nothing(index_elements=["workspace_id", "user_id"])
                    .returning(memberships)
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            raise Conflict("User is already a workspace member")
        return Membership(row["id"], row["user_id"], Role(row["role"]))


@asynccontextmanager
async def workspace_transaction() -> AsyncIterator[WorkspaceRepository]:
    async with get_session_factory()() as session, session.begin():
        yield PostgresWorkspaces(session)
