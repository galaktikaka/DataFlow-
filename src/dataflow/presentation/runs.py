"""Queued pipeline run management endpoints."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel

from dataflow.application.authorization import Authorization
from dataflow.application.runs import Runs
from dataflow.domain.pipelines import PipelineRun, RunStatus
from dataflow.infrastructure.persistence.authorization import membership_transaction
from dataflow.infrastructure.persistence.runs import run_transaction
from dataflow.presentation.access import CurrentUser
from dataflow.presentation.pagination import PageResponse
from dataflow.presentation.workspaces import Limit, Offset

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}", tags=["pipeline runs"])


def run_service() -> Runs:
    return Runs(run_transaction, Authorization(membership_transaction))


Service = Annotated[Runs, Depends(run_service)]
IdempotencyKey = Annotated[str, Header(alias="Idempotency-Key", min_length=1, max_length=128)]


class RunResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    pipeline_id: UUID
    created_by: UUID
    status: RunStatus
    created_at: datetime
    finished_at: datetime | None


def response(run: PipelineRun) -> RunResponse:
    return RunResponse(
        id=run.id,
        workspace_id=run.workspace_id,
        pipeline_id=run.pipeline_id,
        created_by=run.created_by,
        status=run.status,
        created_at=run.created_at,
        finished_at=run.finished_at,
    )


@router.post("/pipelines/{pipeline_id}/runs", status_code=202)
async def create_run(
    workspace_id: UUID, pipeline_id: UUID, key: IdempotencyKey, user: CurrentUser, service: Service
) -> RunResponse:
    return response(await service.create(user.id, workspace_id, pipeline_id, key))


@router.get("/runs")
async def list_runs(
    workspace_id: UUID,
    user: CurrentUser,
    service: Service,
    limit: Limit = 50,
    offset: Offset = 0,
    status: RunStatus | None = None,
    pipeline_id: UUID | None = None,
) -> PageResponse[RunResponse]:
    page = await service.list(user.id, workspace_id, limit, offset, status, pipeline_id)
    return PageResponse(
        items=[response(run) for run in page.items],
        total=page.total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/runs/{run_id}")
async def get_run(
    workspace_id: UUID, run_id: UUID, user: CurrentUser, service: Service
) -> RunResponse:
    return response(await service.get(user.id, workspace_id, run_id))


@router.post("/runs/{run_id}/cancel")
async def cancel_run(
    workspace_id: UUID, run_id: UUID, user: CurrentUser, service: Service
) -> RunResponse:
    return response(await service.cancel(user.id, workspace_id, run_id))
