"""Transactional PostgreSQL identity repository."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from uuid import UUID, uuid4

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from dataflow.application.identity_ports import IdentityRepository
from dataflow.domain.identity import RefreshClaims, User
from dataflow.infrastructure.persistence.database import get_session_factory
from dataflow.infrastructure.persistence.schema import refresh_families, refresh_tokens, users


class PostgresIdentity:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def _user(self, condition: sa.ColumnElement[bool]) -> User | None:
        result = await self.session.execute(sa.select(users).where(condition))
        row = result.mappings().one_or_none()
        if row is None:
            return None
        return User(
            row["id"], row["email"], row["display_name"], row["password_hash"], row["is_active"]
        )

    async def by_email(self, email: str) -> User | None:
        return await self._user(users.c.email == email)

    async def by_id(self, user_id: UUID) -> User | None:
        return await self._user(users.c.id == user_id)

    async def rename(self, user_id: UUID, name: str) -> User | None:
        await self.session.execute(
            users.update().where(users.c.id == user_id).values(display_name=name)
        )
        return await self.by_id(user_id)

    async def add_user(self, user: User) -> bool:
        result = await self.session.execute(
            insert(users)
            .values(
                id=user.id,
                email=user.email,
                display_name=user.display_name,
                password_hash=user.password_hash,
                is_active=user.is_active,
            )
            .on_conflict_do_nothing(index_elements=["email"])
            .returning(users.c.id)
        )
        return result.scalar_one_or_none() is not None

    async def add_family(
        self, user_id: UUID, family_id: UUID, token_hash: str, expires_at: datetime
    ) -> None:
        await self.session.execute(refresh_families.insert().values(id=family_id, user_id=user_id))
        await self.session.execute(
            refresh_tokens.insert().values(
                id=uuid4(), family_id=family_id, token_hash=token_hash, expires_at=expires_at
            )
        )

    async def rotate(
        self,
        claims: RefreshClaims,
        old_hash: str,
        new_hash: str,
        expires_at: datetime,
        now: datetime,
    ) -> bool:
        # Lock the family first so all rotations and replay revocations serialize.
        family = (
            (
                await self.session.execute(
                    sa.select(refresh_families)
                    .where(
                        refresh_families.c.id == claims.family_id,
                        refresh_families.c.user_id == claims.user_id,
                    )
                    .with_for_update()
                )
            )
            .mappings()
            .one_or_none()
        )
        if family is None or family["revoked_at"] is not None:
            return False
        token = (
            (
                await self.session.execute(
                    sa.select(refresh_tokens).where(
                        refresh_tokens.c.family_id == claims.family_id,
                        refresh_tokens.c.token_hash == old_hash,
                    )
                )
            )
            .mappings()
            .one_or_none()
        )
        if token is None:
            return False
        if token["consumed_at"] is not None:
            await self.session.execute(
                refresh_families.update()
                .where(refresh_families.c.id == claims.family_id)
                .values(revoked_at=now)
            )
            return False
        if token["expires_at"] <= now:
            return False
        await self.session.execute(
            refresh_tokens.update()
            .where(refresh_tokens.c.id == token["id"])
            .values(consumed_at=now)
        )
        await self.session.execute(
            refresh_tokens.insert().values(
                id=uuid4(), family_id=claims.family_id, token_hash=new_hash, expires_at=expires_at
            )
        )
        return True


@asynccontextmanager
async def identity_transaction() -> AsyncIterator[IdentityRepository]:
    async with get_session_factory()() as session, session.begin():
        yield PostgresIdentity(session)
