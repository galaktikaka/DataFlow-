"""Pipeline definition endpoints."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from dataflow.application.authorization import Authorization
from dataflow.application.pipelines import Pipelines
from dataflow.domain.pipelines import Pipeline
from dataflow.infrastructure.persistence.authorization import membership_transaction
from dataflow.infrastructure.persistence.pipelines import pipeline_transaction
from dataflow.presentation.access import CurrentUser
from dataflow.presentation.pagination import PageResponse
from dataflow.presentation.workspaces import Limit, Offset

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}/pipelines", tags=["pipelines"])


def pipeline_service() -> Pipelines:
    return Pipelines(pipeline_transaction, Authorization(membership_transaction))


Service = Annotated[Pipelines, Depends(pipeline_service)]


class PipelineRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    source_id: UUID


class PipelineResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    name: str
    source_id: UUID
    version: int
    created_at: datetime


def response(row: Pipeline) -> PipelineResponse:
    return PipelineResponse(
        id=row.id,
        workspace_id=row.workspace_id,
        name=row.name,
        source_id=row.source_id,
        version=row.version,
        created_at=row.created_at,
    )


@router.post("", status_code=201)
async def create(
    workspace_id: UUID, payload: PipelineRequest, user: CurrentUser, service: Service
) -> PipelineResponse:
    return response(await service.create(user.id, workspace_id, payload.name, payload.source_id))


@router.get("")
async def list_pipelines(
    workspace_id: UUID,
    user: CurrentUser,
    service: Service,
    limit: Limit = 50,
    offset: Offset = 0,
    name: str | None = None,
) -> PageResponse[PipelineResponse]:
    page = await service.list(user.id, workspace_id, limit, offset, name)
    return PageResponse(
        items=[response(row) for row in page.items],
        total=page.total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/{pipeline_id}")
async def get_pipeline(
    workspace_id: UUID, pipeline_id: UUID, user: CurrentUser, service: Service
) -> PipelineResponse:
    return response(await service.get(user.id, workspace_id, pipeline_id))
