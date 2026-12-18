"""Workspace and membership HTTP endpoints."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, EmailStr, Field

from dataflow.application.authorization import Authorization
from dataflow.application.workspaces import Workspaces
from dataflow.domain.access import Role
from dataflow.infrastructure.persistence.authorization import membership_transaction
from dataflow.infrastructure.persistence.workspaces import workspace_transaction
from dataflow.presentation.access import CurrentUser
from dataflow.presentation.pagination import PageResponse

router = APIRouter(prefix="/api/v1/workspaces", tags=["workspaces"])


def workspace_service() -> Workspaces:
    return Workspaces(workspace_transaction, Authorization(membership_transaction))


Service = Annotated[Workspaces, Depends(workspace_service)]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]


class WorkspaceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class WorkspaceResponse(BaseModel):
    id: UUID
    name: str
    created_at: datetime


class MemberRequest(BaseModel):
    email: EmailStr
    role: Literal["admin", "editor", "viewer"] = "viewer"


class MemberResponse(BaseModel):
    id: UUID
    user_id: UUID
    role: Role


@router.post("", status_code=201)
async def create(
    payload: WorkspaceRequest, user: CurrentUser, service: Service
) -> WorkspaceResponse:
    row = await service.create(user.id, payload.name)
    return WorkspaceResponse(id=row.id, name=row.name, created_at=row.created_at)


@router.get("")
async def list_workspaces(
    user: CurrentUser, service: Service, limit: Limit = 50, offset: Offset = 0
) -> PageResponse[WorkspaceResponse]:
    page = await service.list_for(user.id, limit, offset)
    return PageResponse(
        items=[
            WorkspaceResponse(id=w.id, name=w.name, created_at=w.created_at) for w in page.items
        ],
        total=page.total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/{workspace_id}/members")
async def members(
    workspace_id: UUID, user: CurrentUser, service: Service, limit: Limit = 50, offset: Offset = 0
) -> PageResponse[MemberResponse]:
    page = await service.members(user.id, workspace_id, limit, offset)
    return PageResponse(
        items=[MemberResponse(id=m.id, user_id=m.user_id, role=m.role) for m in page.items],
        total=page.total,
        limit=page.limit,
        offset=page.offset,
    )


@router.post("/{workspace_id}/members", status_code=201)
async def add_member(
    workspace_id: UUID, payload: MemberRequest, user: CurrentUser, service: Service
) -> MemberResponse:
    row = await service.add_member(user.id, workspace_id, str(payload.email), Role(payload.role))
    return MemberResponse(id=row.id, user_id=row.user_id, role=row.role)
