"""PostgreSQL run requests with concurrent idempotency."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import UUID

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncSession

from dataflow.application.runs import RunRepository
from dataflow.domain.errors import Conflict, NotFound
from dataflow.domain.pipelines import PipelineRun, RunStatus, cancel_status
from dataflow.domain.workspace import Page
from dataflow.infrastructure.persistence.audit import PostgresAuditWriter
from dataflow.infrastructure.persistence.database import get_session_factory
from dataflow.infrastructure.persistence.schema import pipelines, runs


def run_from(row: RowMapping) -> PipelineRun:
    return PipelineRun(
        row["id"],
        row["workspace_id"],
        row["pipeline_id"],
        row["created_by"],
        row["idempotency_key"],
        RunStatus(row["status"]),
        row["created_at"],
        row["finished_at"],
    )


class PostgresRuns(PostgresAuditWriter):
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self, run_id: UUID, workspace_id: UUID, pipeline_id: UUID, user_id: UUID, key: str
    ) -> tuple[PipelineRun, bool]:
        pipeline = await self.session.scalar(
            sa.select(pipelines.c.id).where(
                pipelines.c.workspace_id == workspace_id, pipelines.c.id == pipeline_id
            )
        )
        if pipeline is None:
            raise NotFound("Pipeline not found")
        row = (
            (
                await self.session.execute(
                    insert(runs)
                    .values(
                        id=run_id,
                        workspace_id=workspace_id,
                        pipeline_id=pipeline_id,
                        created_by=user_id,
                        idempotency_key=key,
                        status=RunStatus.QUEUED.value,
                    )
                    .on_conflict_do_nothing(index_elements=["workspace_id", "idempotency_key"])
                    .returning(runs)
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is not None:
            return run_from(row), True
        existing = (
            (
                await self.session.execute(
                    sa.select(runs).where(
                        runs.c.workspace_id == workspace_id, runs.c.idempotency_key == key
                    )
                )
            )
            .mappings()
            .one()
        )
        if existing["pipeline_id"] != pipeline_id or existing["created_by"] != user_id:
            raise Conflict("Idempotency-Key was already used for a different request")
        return run_from(existing), False

    async def get(self, workspace_id: UUID, run_id: UUID) -> PipelineRun | None:
        row = (
            (
                await self.session.execute(
                    sa.select(runs).where(runs.c.workspace_id == workspace_id, runs.c.id == run_id)
                )
            )
            .mappings()
            .one_or_none()
        )
        return run_from(row) if row else None

    async def cancel(self, workspace_id: UUID, run_id: UUID) -> tuple[PipelineRun | None, bool]:
        row = (
            (
                await self.session.execute(
                    sa.select(runs)
                    .where(runs.c.workspace_id == workspace_id, runs.c.id == run_id)
                    .with_for_update()
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None, False
        status = cancel_status(RunStatus(row["status"]))
        if row["status"] == status.value:
            return run_from(row), False
        result = await self.session.execute(
            runs.update()
            .where(runs.c.workspace_id == workspace_id, runs.c.id == run_id)
            .values(status=status.value, finished_at=datetime.now(UTC))
            .returning(runs)
        )
        updated = result.mappings().one()
        return run_from(updated), True

    async def list(
        self,
        workspace_id: UUID,
        limit: int,
        offset: int,
        status: RunStatus | None,
        pipeline_id: UUID | None,
    ) -> Page[PipelineRun]:
        base = sa.select(runs).where(runs.c.workspace_id == workspace_id)
        if status:
            base = base.where(runs.c.status == status.value)
        if pipeline_id:
            base = base.where(runs.c.pipeline_id == pipeline_id)
        total = await self.session.scalar(sa.select(sa.func.count()).select_from(base.subquery()))
        rows = (
            await self.session.execute(
                base.order_by(runs.c.created_at.desc(), runs.c.id).limit(limit).offset(offset)
            )
        ).mappings()
        return Page(tuple(run_from(row) for row in rows), total or 0, limit, offset)


@asynccontextmanager
async def run_transaction() -> AsyncIterator[RunRepository]:
    async with get_session_factory()() as session, session.begin():
        yield PostgresRuns(session)
