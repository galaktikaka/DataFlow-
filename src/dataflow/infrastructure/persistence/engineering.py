"""Transactional execution requests and workspace-local pipeline checks."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from dataflow.application.engineering import EngineeringRepository
from dataflow.domain.errors import Conflict, InvalidInput, NotFound
from dataflow.infrastructure.persistence.database import get_session_factory
from dataflow.infrastructure.persistence.schema import (
    etl_batches,
    etl_requests,
    pipelines,
    runs,
    sources,
)


class PostgresEngineering:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def prepare(
        self, workspace: UUID, run: UUID, mode: str, options: dict[str, object]
    ) -> None:
        result = await self.session.execute(
            sa.select(runs.c.status, sources.c.kind)
            .select_from(
                runs.join(
                    pipelines,
                    sa.and_(
                        runs.c.pipeline_id == pipelines.c.id,
                        runs.c.workspace_id == pipelines.c.workspace_id,
                    ),
                ).join(
                    sources,
                    sa.and_(
                        pipelines.c.source_id == sources.c.id,
                        pipelines.c.workspace_id == sources.c.workspace_id,
                    ),
                )
            )
            .where(runs.c.workspace_id == workspace, runs.c.id == run)
            .with_for_update(of=runs)
        )
        row = result.one_or_none()
        if row is None:
            raise NotFound("Run not found")
        if row.status in ("succeeded", "failed"):
            existing = await self.session.scalar(
                sa.select(etl_requests.c.options).where(etl_requests.c.run_id == run)
            )
            if existing != options:
                raise Conflict("Execution options are already fixed for this run")
            return
        if row.status not in ("queued", "running"):
            raise Conflict("Cancelled requests cannot be dispatched")
        if (mode == "stream") != (row.kind == "kafka"):
            raise InvalidInput("Stream mode requires a Kafka source")
        await self.session.execute(
            insert(etl_requests)
            .values(run_id=run, mode=mode, options=options)
            .on_conflict_do_nothing(index_elements=["run_id"])
        )
        existing = await self.session.scalar(
            sa.select(etl_requests.c.options).where(etl_requests.c.run_id == run)
        )
        if existing != options:
            raise Conflict("Execution options are already fixed for this run")

    async def pipeline_exists(self, workspace: UUID, pipeline: UUID) -> bool:
        value = await self.session.scalar(
            sa.select(pipelines.c.id).where(
                pipelines.c.workspace_id == workspace, pipelines.c.id == pipeline
            )
        )
        return value is not None

    async def lineage(
        self, workspace: UUID, run: UUID, limit: int, offset: int
    ) -> list[dict[str, object]]:
        exists = await self.session.scalar(
            sa.select(runs.c.id).where(runs.c.workspace_id == workspace, runs.c.id == run)
        )
        if exists is None:
            raise NotFound("Run not found")
        rows = (
            await self.session.execute(
                sa.select(etl_batches)
                .where(etl_batches.c.run_id == run)
                .order_by(etl_batches.c.created_at, etl_batches.c.bronze_key)
                .limit(limit)
                .offset(offset)
            )
        ).mappings()
        return [dict(row) for row in rows]


@asynccontextmanager
async def engineering_transaction() -> AsyncIterator[EngineeringRepository]:
    async with get_session_factory()() as session, session.begin():
        yield PostgresEngineering(session)
