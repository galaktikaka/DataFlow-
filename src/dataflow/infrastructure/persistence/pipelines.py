"""PostgreSQL pipeline definitions."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncSession

from dataflow.application.pipelines import PipelineRepository
from dataflow.domain.errors import Conflict, NotFound
from dataflow.domain.pipelines import Pipeline
from dataflow.domain.workspace import Page
from dataflow.infrastructure.persistence.audit import PostgresAuditWriter
from dataflow.infrastructure.persistence.database import get_session_factory
from dataflow.infrastructure.persistence.schema import pipelines, sources


def pipeline_from(row: RowMapping) -> Pipeline:
    return Pipeline(
        row["id"],
        row["workspace_id"],
        row["name"],
        row["source_id"],
        row["version"],
        row["created_at"],
    )


class PostgresPipelines(PostgresAuditWriter):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self, pipeline_id: UUID, workspace_id: UUID, name: str, source_id: UUID
    ) -> Pipeline:
        source = await self.session.scalar(
            sa.select(sources.c.id).where(
                sources.c.workspace_id == workspace_id, sources.c.id == source_id
            )
        )
        if source is None:
            raise NotFound("Data source not found")
        row = (
            (
                await self.session.execute(
                    insert(pipelines)
                    .values(
                        id=pipeline_id,
                        workspace_id=workspace_id,
                        name=name,
                        source_id=source_id,
                        config={"source_id": str(source_id)},
                    )
                    .on_conflict_do_nothing(index_elements=["workspace_id", "name"])
                    .returning(pipelines)
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            raise Conflict("Pipeline name already exists")
        return pipeline_from(row)

    async def get(self, workspace_id: UUID, pipeline_id: UUID) -> Pipeline | None:
        row = (
            (
                await self.session.execute(
                    sa.select(pipelines).where(
                        pipelines.c.workspace_id == workspace_id, pipelines.c.id == pipeline_id
                    )
                )
            )
            .mappings()
            .one_or_none()
        )
        return pipeline_from(row) if row else None

    async def list(
        self, workspace_id: UUID, limit: int, offset: int, name: str | None
    ) -> Page[Pipeline]:
        base = sa.select(pipelines).where(pipelines.c.workspace_id == workspace_id)
        if name:
            base = base.where(pipelines.c.name == name)
        total = await self.session.scalar(sa.select(sa.func.count()).select_from(base.subquery()))
        rows = (
            await self.session.execute(
                base.order_by(pipelines.c.created_at.desc(), pipelines.c.id)
                .limit(limit)
                .offset(offset)
            )
        ).mappings()
        return Page(tuple(pipeline_from(row) for row in rows), total or 0, limit, offset)


@asynccontextmanager
async def pipeline_transaction() -> AsyncIterator[PipelineRepository]:
    async with get_session_factory()() as session, session.begin():
        yield PostgresPipelines(session)
