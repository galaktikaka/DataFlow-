"""HTTP dependencies for identity and workspace permissions."""

from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from dataflow.application.authentication import Authentication
from dataflow.application.authorization import Authorization
from dataflow.domain.access import Permission, Role
from dataflow.domain.errors import Unauthenticated
from dataflow.domain.identity import User
from dataflow.infrastructure.persistence.authorization import membership_transaction
from dataflow.presentation.dependencies import authentication

bearer = HTTPBearer(auto_error=False)
Auth = Annotated[Authentication, Depends(authentication)]


async def current_user(
    auth: Auth, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
) -> User:
    if credentials is None:
        raise Unauthenticated("Authentication required")
    return await auth.current_user(credentials.credentials)


CurrentUser = Annotated[User, Depends(current_user)]


def authorization() -> Authorization:
    return Authorization(membership_transaction)


Access = Annotated[Authorization, Depends(authorization)]


async def require_read(workspace_id: UUID, user: CurrentUser, access: Access) -> Role:
    return await access.require(user.id, workspace_id, Permission.READ)


async def require_write(workspace_id: UUID, user: CurrentUser, access: Access) -> Role:
    return await access.require(user.id, workspace_id, Permission.WRITE)


async def require_manage(workspace_id: UUID, user: CurrentUser, access: Access) -> Role:
    return await access.require(user.id, workspace_id, Permission.MANAGE)


Reader = Annotated[Role, Depends(require_read)]
Writer = Annotated[Role, Depends(require_write)]
Manager = Annotated[Role, Depends(require_manage)]
