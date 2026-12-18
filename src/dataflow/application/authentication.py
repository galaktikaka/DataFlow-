"""Registration, login and refresh rotation."""

from datetime import UTC, datetime
from hashlib import sha256
from uuid import UUID, uuid4

from dataflow.application.identity_ports import IdentityTransaction, Passwords, Tokens
from dataflow.domain.errors import Conflict, InvalidInput, Unauthenticated
from dataflow.domain.identity import TokenPair, User


def token_hash(token_id: UUID) -> str:
    return sha256(str(token_id).encode()).hexdigest()


class Authentication:
    def __init__(
        self, transaction: IdentityTransaction, passwords: Passwords, tokens: Tokens
    ) -> None:
        self.transaction = transaction
        self.passwords = passwords
        self.tokens = tokens

    async def register(self, email: str, display_name: str, password: str) -> User:
        if not 12 <= len(password) <= 128:
            raise InvalidInput("Password must contain 12 to 128 characters")
        display_name = display_name.strip()
        if not 1 <= len(display_name) <= 120:
            raise InvalidInput("Display name must contain 1 to 120 characters")
        user = User(
            id=uuid4(),
            email=email.strip().lower(),
            display_name=display_name.strip(),
            password_hash=await self.passwords.hash(password),
        )
        async with self.transaction() as repo:
            if not await repo.add_user(user):
                raise Conflict("Email is already registered")
        return user

    async def login(self, email: str, password: str) -> TokenPair:
        async with self.transaction() as repo:
            user = await repo.by_email(email.strip().lower())
        valid = await self.passwords.verify(password, user.password_hash if user else None)
        if not valid or user is None or not user.is_active:
            raise Unauthenticated("Invalid email or password")
        family, token_id = uuid4(), uuid4()
        issued = self.tokens.issue(user.id, family, token_id)
        async with self.transaction() as repo:
            await repo.add_family(user.id, family, token_hash(token_id), issued.refresh_expires_at)
        return issued.pair

    async def refresh(self, token: str) -> TokenPair:
        claims = self.tokens.refresh_claims(token)
        token_id = uuid4()
        issued = self.tokens.issue(claims.user_id, claims.family_id, token_id)
        async with self.transaction() as repo:
            user = await repo.by_id(claims.user_id)
            valid = user is not None and user.is_active
            if valid:
                valid = await repo.rotate(
                    claims,
                    token_hash(claims.token_id),
                    token_hash(token_id),
                    issued.refresh_expires_at,
                    datetime.now(UTC),
                )
        # A replay can revoke the family. Exit the transaction before reporting failure.
        if not valid:
            raise Unauthenticated("Refresh token is invalid or has already been used")
        return issued.pair

    async def current_user(self, token: str) -> User:
        user_id = self.tokens.access_subject(token)
        async with self.transaction() as repo:
            user = await repo.by_id(user_id)
        if user is None or not user.is_active:
            raise Unauthenticated("Invalid access token")
        return user
