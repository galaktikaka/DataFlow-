"""PostgreSQL source definitions."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncSession

from dataflow.application.sources import SourceRepository
from dataflow.domain.errors import Conflict
from dataflow.domain.sources import DataSource, StoredSource
from dataflow.domain.workspace import Page
from dataflow.infrastructure.persistence.audit import PostgresAuditWriter
from dataflow.infrastructure.persistence.database import get_session_factory
from dataflow.infrastructure.persistence.schema import sources


def source_from(row: RowMapping) -> DataSource:
    return DataSource(
        row["id"], row["workspace_id"], row["name"], row["kind"], row["config"], row["created_at"]
    )


class PostgresSources(PostgresAuditWriter):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, source: DataSource, encrypted: str | None) -> DataSource:
        row = (
            (
                await self.session.execute(
                    insert(sources)
                    .values(
                        id=source.id,
                        workspace_id=source.workspace_id,
                        name=source.name,
                        kind=source.kind,
                        config=source.config,
                        encrypted_credentials=encrypted,
                    )
                    .on_conflict_do_nothing(index_elements=["workspace_id", "name"])
                    .returning(sources)
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            raise Conflict("Source name already exists")
        return source_from(row)

    async def get(self, workspace_id: UUID, source_id: UUID) -> StoredSource | None:
        row = (
            (
                await self.session.execute(
                    sa.select(sources).where(
                        sources.c.workspace_id == workspace_id, sources.c.id == source_id
                    )
                )
            )
            .mappings()
            .one_or_none()
        )
        return StoredSource(source_from(row), row["encrypted_credentials"]) if row else None

    async def list(
        self, workspace_id: UUID, limit: int, offset: int, kind: str | None
    ) -> Page[DataSource]:
        base = sa.select(sources).where(sources.c.workspace_id == workspace_id)
        if kind:
            base = base.where(sources.c.kind == kind)
        total = await self.session.scalar(sa.select(sa.func.count()).select_from(base.subquery()))
        rows = (
            await self.session.execute(
                base.order_by(sources.c.created_at.desc(), sources.c.id).limit(limit).offset(offset)
            )
        ).mappings()
        return Page(tuple(source_from(row) for row in rows), total or 0, limit, offset)


@asynccontextmanager
async def source_transaction() -> AsyncIterator[SourceRepository]:
    async with get_session_factory()() as session, session.begin():
        yield PostgresSources(session)
