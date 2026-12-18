"""Airflow execution and workspace-scoped Gold analytics endpoints."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from dataflow.application.authorization import Authorization
from dataflow.application.engineering import Engineering
from dataflow.domain.errors import Unavailable
from dataflow.infrastructure.engineering import AirflowDispatcher, ClickHouseAnalytics
from dataflow.infrastructure.persistence.authorization import membership_transaction
from dataflow.infrastructure.persistence.engineering import engineering_transaction
from dataflow.infrastructure.settings import get_settings
from dataflow.presentation.access import CurrentUser

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}", tags=["data engineering"])


def engineering_service() -> Engineering:
    settings = get_settings()
    if not settings.engineering_enabled:
        raise Unavailable("Data engineering is not configured")
    return Engineering(
        engineering_transaction,
        Authorization(membership_transaction),
        AirflowDispatcher(settings),
        ClickHouseAnalytics(settings),
    )


Service = Annotated[Engineering, Depends(engineering_service)]


class ExecutionRequest(BaseModel):
    mode: Literal["full", "incremental", "backfill", "stream"] = "incremental"
    batch_size: int = Field(default=1000, ge=1, le=100_000)
    start: datetime | None = None
    end: datetime | None = None
    max_seconds: int = Field(default=30, ge=1, le=3600)


class DispatchResponse(BaseModel):
    run_id: UUID
    dag_run_id: str


@router.post("/runs/{run_id}/execute", status_code=202)
async def execute(
    workspace_id: UUID, run_id: UUID, payload: ExecutionRequest, user: CurrentUser, service: Service
) -> DispatchResponse:
    dag_run = await service.execute(
        user.id,
        workspace_id,
        run_id,
        payload.mode,
        payload.batch_size,
        payload.start,
        payload.end,
        payload.max_seconds,
    )
    return DispatchResponse(run_id=run_id, dag_run_id=dag_run)


@router.get("/analytics/{metric}")
async def analytics(
    workspace_id: UUID,
    metric: str,
    pipeline_id: UUID,
    user: CurrentUser,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict[str, object]:
    return {
        "items": await service.metric(user.id, workspace_id, pipeline_id, metric, limit, offset),
        "limit": limit,
        "offset": offset,
    }


@router.get("/runs/{run_id}/lineage")
async def lineage(
    workspace_id: UUID,
    run_id: UUID,
    user: CurrentUser,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict[str, object]:
    return {
        "items": await service.run_lineage(user.id, workspace_id, run_id, limit, offset),
        "limit": limit,
        "offset": offset,
    }
