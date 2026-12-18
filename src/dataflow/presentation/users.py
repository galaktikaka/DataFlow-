"""Current user profile endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from dataflow.application.users import Users
from dataflow.infrastructure.persistence.identity import identity_transaction
from dataflow.presentation.access import CurrentUser
from dataflow.presentation.auth import UserResponse

router = APIRouter(prefix="/api/v1/users", tags=["users"])


def users_service() -> Users:
    return Users(identity_transaction)


UserService = Annotated[Users, Depends(users_service)]


class ProfileUpdate(BaseModel):
    display_name: str = Field(min_length=1, max_length=120)


@router.get("/me", response_model=UserResponse)
async def me(user: CurrentUser) -> UserResponse:
    return UserResponse(id=user.id, email=user.email, display_name=user.display_name)


@router.patch("/me", response_model=UserResponse)
async def update_me(
    payload: ProfileUpdate, user: CurrentUser, service: UserService
) -> UserResponse:
    updated = await service.rename(user.id, payload.display_name)
    return UserResponse(id=updated.id, email=updated.email, display_name=updated.display_name)
