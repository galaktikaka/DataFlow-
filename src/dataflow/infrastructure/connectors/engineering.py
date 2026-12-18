"""Source registrations for the optional engineering runtime."""

import asyncio
import json
import re
from itertools import islice
from pathlib import Path

from dataflow.domain.connectors import preview_limit
from dataflow.domain.errors import InvalidInput, Unavailable

_TOPIC = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class JsonConnector:
    kind = "json"
    config_fields = frozenset({"path"})
    credential_fields: frozenset[str] = frozenset()

    def __init__(self, root: str) -> None:
        self.root = Path(root).resolve()

    def read(self, config: dict[str, object], limit: int) -> list[dict[str, object]]:
        raw = config.get("path")
        if not isinstance(raw, str) or Path(raw).is_absolute():
            raise InvalidInput("JSON path must be relative to the source root")
        try:
            path = (self.root / raw).resolve(strict=True)
            if not path.is_relative_to(self.root) or not path.is_file():
                raise InvalidInput("JSON path must be inside the source root")
            if path.suffix.lower() not in {".json", ".jsonl", ".ndjson"}:
                raise InvalidInput("Unsupported JSON file extension")
            if path.suffix.lower() == ".json" and path.stat().st_size > 16 * 1024 * 1024:
                raise InvalidInput("JSON preview file exceeds 16 MiB")
            with path.open(encoding="utf-8") as handle:
                if path.suffix.lower() == ".json":
                    rows = json.load(handle)
                else:
                    rows = [json.loads(line) for line in islice(handle, limit) if line.strip()]
            if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
                raise InvalidInput("JSON must contain objects")
            return rows[:limit]
        except (OSError, ValueError, UnicodeError) as exc:
            raise InvalidInput("JSON source could not be read") from exc

    async def validate(self, config: dict[str, object], credentials: dict[str, object]) -> None:
        if credentials:
            raise InvalidInput("JSON sources do not accept credentials")
        await asyncio.to_thread(self.read, config, 1)

    async def preview(
        self, config: dict[str, object], credentials: dict[str, object], limit: int
    ) -> list[dict[str, object]]:
        preview_limit(limit)
        if credentials:
            raise InvalidInput("JSON sources do not accept credentials")
        return await asyncio.to_thread(self.read, config, limit)


class RuntimeConnector:
    """Register a workspace-relative source. The worker performs the remote read."""

    credential_fields: frozenset[str] = frozenset()

    def __init__(self, kind: str) -> None:
        self.kind = kind
        self.config_fields = frozenset({"key" if kind == "s3" else "topic"})

    async def validate(self, config: dict[str, object], credentials: dict[str, object]) -> None:
        value = config.get("key" if self.kind == "s3" else "topic")
        if credentials or not isinstance(value, str) or not value:
            raise InvalidInput("A source key or topic is required without credentials")
        if self.kind == "s3" and (
            len(value) > 512 or value.startswith("/") or ".." in value.split("/")
        ):
            raise InvalidInput("Invalid workspace-relative S3 key")
        if self.kind == "kafka" and not _TOPIC.fullmatch(value):
            raise InvalidInput("Invalid logical Kafka topic")

    async def preview(
        self, config: dict[str, object], credentials: dict[str, object], limit: int
    ) -> list[dict[str, object]]:
        raise Unavailable("This source is read by the engineering runtime")
