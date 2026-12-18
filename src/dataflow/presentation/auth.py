"""Versioned authentication endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr, Field

from dataflow.application.authentication import Authentication
from dataflow.presentation.dependencies import authentication

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])
Auth = Annotated[Authentication, Depends(authentication)]


class RegisterRequest(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=12, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=4096)


class UserResponse(BaseModel):
    id: UUID
    email: str
    display_name: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    expires_in: int


@router.post("/register", status_code=201, response_model=UserResponse)
async def register(payload: RegisterRequest, auth: Auth) -> UserResponse:
    user = await auth.register(str(payload.email), payload.display_name, payload.password)
    return UserResponse(id=user.id, email=user.email, display_name=user.display_name)


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, auth: Auth) -> TokenResponse:
    pair = await auth.login(str(payload.email), payload.password)
    return TokenResponse(**{name: getattr(pair, name) for name in TokenResponse.model_fields})


@router.post("/refresh", response_model=TokenResponse)
async def refresh(payload: RefreshRequest, auth: Auth) -> TokenResponse:
    pair = await auth.refresh(payload.refresh_token)
    return TokenResponse(**{name: getattr(pair, name) for name in TokenResponse.model_fields})
