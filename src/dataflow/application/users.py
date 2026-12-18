"""User profile use cases."""

from uuid import UUID

from dataflow.application.identity_ports import IdentityTransaction
from dataflow.domain.errors import InvalidInput, NotFound
from dataflow.domain.identity import User


class Users:
    def __init__(self, transaction: IdentityTransaction) -> None:
        self.transaction = transaction

    async def rename(self, user_id: UUID, display_name: str) -> User:
        name = display_name.strip()
        if not 1 <= len(name) <= 120:
            raise InvalidInput("Display name must contain 1 to 120 characters")
        async with self.transaction() as repo:
            user = await repo.rename(user_id, name)
            if user is None:
                raise NotFound("User not found")
        return user
