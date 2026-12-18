"""Workspace audit history endpoints."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from dataflow.application.audit import AuditHistory
from dataflow.application.authorization import Authorization
from dataflow.infrastructure.persistence.audit import audit_transaction
from dataflow.infrastructure.persistence.authorization import membership_transaction
from dataflow.presentation.access import CurrentUser
from dataflow.presentation.pagination import PageResponse
from dataflow.presentation.workspaces import Limit, Offset

router = APIRouter(prefix="/api/v1/workspaces/{workspace_id}", tags=["audit"])


def audit_service() -> AuditHistory:
    return AuditHistory(audit_transaction, Authorization(membership_transaction))


Service = Annotated[AuditHistory, Depends(audit_service)]


class AuditResponse(BaseModel):
    id: UUID
    actor_id: UUID | None
    action: str
    resource_id: UUID
    request_id: str | None
    created_at: datetime


@router.get("/audit-logs")
async def list_audit(
    workspace_id: UUID,
    user: CurrentUser,
    service: Service,
    limit: Limit = 50,
    offset: Offset = 0,
    action: str | None = None,
) -> PageResponse[AuditResponse]:
    page = await service.list(user.id, workspace_id, limit, offset, action)
    return PageResponse(
        items=[
            AuditResponse(
                id=e.id,
                actor_id=e.actor_id,
                action=e.action,
                resource_id=e.resource_id,
                request_id=e.request_id,
                created_at=e.created_at,
            )
            for e in page.items
        ],
        total=page.total,
        limit=page.limit,
        offset=page.offset,
    )
