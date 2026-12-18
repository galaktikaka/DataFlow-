"""Workspace-scoped source endpoints."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from dataflow.application.authorization import Authorization
from dataflow.application.sources import Sources
from dataflow.domain.sources import DataSource
from dataflow.infrastructure.connectors.registry import connector_registry
from dataflow.infrastructure.persistence.authorization import membership_transaction
from dataflow.infrastructure.persistence.sources import source_transaction
from dataflow.infrastructure.security.credentials import FernetCredentials
from dataflow.infrastructure.settings import get_settings
from dataflow.presentation.access import CurrentUser
from dataflow.presentation.pagination import PageResponse
from dataflow.presentation.workspaces import Limit, Offset

router = APIRouter(prefix="/api/v1", tags=["data sources"])


def sources_service() -> Sources:
    return Sources(
        source_transaction,
        Authorization(membership_transaction),
        connector_registry(),
        FernetCredentials(get_settings()),
    )


Service = Annotated[Sources, Depends(sources_service)]


class SourceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    kind: str = Field(min_length=1, max_length=32)
    config: dict[str, object]
    credentials: dict[str, object] = Field(default_factory=dict, repr=False)


class SourceResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    name: str
    kind: str
    config: dict[str, object]
    created_at: datetime


def response(source: DataSource) -> SourceResponse:
    return SourceResponse(
        id=source.id,
        workspace_id=source.workspace_id,
        name=source.name,
        kind=source.kind,
        config=source.config,
        created_at=source.created_at,
    )


@router.get("/connectors")
async def connectors(user: CurrentUser) -> dict[str, tuple[str, ...]]:
    return {"kinds": connector_registry().kinds()}


@router.post("/workspaces/{workspace_id}/data-sources", status_code=201)
async def create_source(
    workspace_id: UUID, payload: SourceRequest, user: CurrentUser, service: Service
) -> SourceResponse:
    source = await service.create(
        user.id, workspace_id, payload.name, payload.kind, payload.config, payload.credentials
    )
    return response(source)


@router.get("/workspaces/{workspace_id}/data-sources")
async def list_sources(
    workspace_id: UUID,
    user: CurrentUser,
    service: Service,
    limit: Limit = 50,
    offset: Offset = 0,
    kind: str | None = None,
) -> PageResponse[SourceResponse]:
    page = await service.list_for_workspace(user.id, workspace_id, limit, offset, kind)
    return PageResponse(
        items=[response(item) for item in page.items],
        total=page.total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/workspaces/{workspace_id}/data-sources/{source_id}/preview")
async def preview(
    workspace_id: UUID,
    source_id: UUID,
    user: CurrentUser,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> dict[str, object]:
    return {"items": await service.preview(user.id, workspace_id, source_id, limit), "limit": limit}
