"""Source connector capability contracts."""

from typing import Protocol


class SourceConnector(Protocol):
    kind: str
    config_fields: frozenset[str]
    credential_fields: frozenset[str]

    async def validate(self, config: dict[str, object], credentials: dict[str, object]) -> None: ...
    async def preview(
        self, config: dict[str, object], credentials: dict[str, object], limit: int
    ) -> list[dict[str, object]]: ...


def preview_limit(limit: int) -> None:
    from dataflow.domain.errors import InvalidInput

    if not 1 <= limit <= 100:
        raise InvalidInput("Preview limit must be between 1 and 100")
