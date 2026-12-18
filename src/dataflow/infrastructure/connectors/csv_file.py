"""Bounded CSV preview from a configured local directory."""

import asyncio
import csv
from itertools import islice
from pathlib import Path

from dataflow.domain.connectors import preview_limit
from dataflow.domain.errors import InvalidInput, Unavailable


class CsvConnector:
    kind = "csv"
    config_fields = frozenset({"path"})
    credential_fields: frozenset[str] = frozenset()

    def __init__(self, root: str) -> None:
        self.root = Path(root).resolve()

    def _path(self, config: dict[str, object]) -> Path:
        raw = config.get("path")
        if not isinstance(raw, str) or Path(raw).is_absolute():
            raise InvalidInput("CSV path must be relative to the configured root")
        try:
            path = (self.root / raw).resolve(strict=True)
        except OSError as exc:
            raise InvalidInput("CSV file does not exist") from exc
        if (
            not path.is_relative_to(self.root)
            or not path.is_file()
            or path.suffix.lower() != ".csv"
        ):
            raise InvalidInput("CSV path must identify a CSV file inside the configured root")
        return path

    def _read(self, config: dict[str, object], limit: int) -> list[dict[str, object]]:
        try:
            with self._path(config).open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                fields = reader.fieldnames
                if not fields or len(fields) != len(set(fields)) or any(not f for f in fields):
                    raise InvalidInput("CSV requires unique, nonempty column names")
                result: list[dict[str, object]] = []
                for row in islice(reader, limit):
                    if None in row:
                        raise InvalidInput("CSV row has more fields than the header")
                    result.append(dict(row))
                return result
        except (OSError, UnicodeError, csv.Error) as exc:
            raise Unavailable("CSV source could not be read") from exc

    async def validate(self, config: dict[str, object], credentials: dict[str, object]) -> None:
        if credentials:
            raise InvalidInput("CSV sources do not accept credentials")
        await asyncio.to_thread(self._read, config, 1)

    async def preview(
        self, config: dict[str, object], credentials: dict[str, object], limit: int
    ) -> list[dict[str, object]]:
        preview_limit(limit)
        if credentials:
            raise InvalidInput("CSV sources do not accept credentials")
        return await asyncio.to_thread(self._read, config, limit)
