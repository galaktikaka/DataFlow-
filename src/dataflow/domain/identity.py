"""Identity values shared across application boundaries."""

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class User:
    id: UUID
    email: str
    display_name: str
    password_hash: str = field(repr=False)
    is_active: bool = True


@dataclass(frozen=True, slots=True)
class TokenPair:
    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    expires_in: int
    token_type: str = "bearer"


@dataclass(frozen=True, slots=True)
class RefreshClaims:
    user_id: UUID
    family_id: UUID
    token_id: UUID


@dataclass(frozen=True, slots=True)
class IssuedTokens:
    pair: TokenPair
    refresh_expires_at: datetime
