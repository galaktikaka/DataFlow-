"""Transactional audit writes and workspace-scoped reads."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncSession

from dataflow.application.audit import AuditRepository, request_id
from dataflow.domain.audit import AuditEntry
from dataflow.domain.workspace import Page
from dataflow.infrastructure.persistence.database import get_session_factory
from dataflow.infrastructure.persistence.schema import audit_logs


class PostgresAuditWriter:
    session: AsyncSession

    async def record(
        self, workspace_id: UUID, actor_id: UUID, action: str, resource_id: UUID
    ) -> None:
        await self.session.execute(
            audit_logs.insert().values(
                id=uuid4(),
                workspace_id=workspace_id,
                actor_id=actor_id,
                action=action,
                resource_id=resource_id,
                request_id=request_id.get(),
            )
        )


def entry_from(row: RowMapping) -> AuditEntry:
    return AuditEntry(
        row["id"],
        row["workspace_id"],
        row["actor_id"],
        row["action"],
        row["resource_id"],
        row["request_id"],
        row["created_at"],
    )


class PostgresAudit:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list(
        self, workspace_id: UUID, limit: int, offset: int, action: str | None
    ) -> Page[AuditEntry]:
        base = sa.select(audit_logs).where(audit_logs.c.workspace_id == workspace_id)
        if action:
            base = base.where(audit_logs.c.action == action)
        total = await self.session.scalar(sa.select(sa.func.count()).select_from(base.subquery()))
        rows = (
            await self.session.execute(
                base.order_by(audit_logs.c.created_at.desc(), audit_logs.c.id)
                .limit(limit)
                .offset(offset)
            )
        ).mappings()
        return Page(tuple(entry_from(row) for row in rows), total or 0, limit, offset)


@asynccontextmanager
async def audit_transaction() -> AsyncIterator[AuditRepository]:
    async with get_session_factory()() as session, session.begin():
        yield PostgresAudit(session)
