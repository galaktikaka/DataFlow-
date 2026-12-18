"""Read-only PostgreSQL source validation and bounded previews."""

import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from dataflow.domain.connectors import preview_limit
from dataflow.domain.errors import InvalidInput, Unavailable

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def identifier(value: object) -> str:
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise InvalidInput("Table and column names must be SQL identifiers")
    return f'"{value}"'


def select_query(config: dict[str, object]) -> str:
    table = config.get("table")
    if not isinstance(table, str) or not 1 <= len(table.split(".")) <= 2:
        raise InvalidInput("PostgreSQL requires a table name")
    quoted_table = ".".join(identifier(part) for part in table.split("."))
    columns = config.get("columns")
    if columns is None:
        selected = "*"
    elif isinstance(columns, list) and columns:
        selected = ", ".join(identifier(column) for column in columns)
    else:
        raise InvalidInput("Columns must be a nonempty list")
    return f"SELECT {selected} FROM {quoted_table}"


def json_value(value: object) -> object:
    if isinstance(value, datetime | date | UUID | Decimal):
        return str(value)
    if isinstance(value, bytes):
        return "<binary>"
    if value is None or isinstance(value, str | int | float | bool):
        return value
    return str(value)


class PostgresConnector:
    kind = "postgres"
    config_fields = frozenset({"host", "port", "database", "table", "columns", "tls"})
    credential_fields = frozenset({"user", "password"})

    def __init__(self, allowed_hosts: set[str]) -> None:
        self.allowed_hosts = {host.lower() for host in allowed_hosts}

    async def _connect(self, config: dict[str, object], credentials: dict[str, object]) -> Any:
        import asyncpg

        host, database = config.get("host"), config.get("database")
        user, password = credentials.get("user"), credentials.get("password")
        port = config.get("port", 5432)
        if not isinstance(host, str) or host.lower() not in self.allowed_hosts:
            raise InvalidInput("PostgreSQL host is not allowed")
        if not all(isinstance(v, str) and v for v in (database, user, password)):
            raise InvalidInput("PostgreSQL database, user and password are required")
        if not isinstance(port, int) or isinstance(port, bool) or not 1 <= port <= 65535:
            raise InvalidInput("Invalid PostgreSQL port")
        tls = config.get("tls", True)
        if not isinstance(tls, bool):
            raise InvalidInput("TLS must be a boolean")
        try:
            return await asyncpg.connect(
                host=host,
                port=port,
                database=database,
                user=user,
                password=password,
                ssl="require" if tls else False,
                timeout=5,
                command_timeout=5,
                server_settings={"default_transaction_read_only": "on"},
            )
        except Exception as exc:
            raise Unavailable("PostgreSQL source is unavailable") from exc

    async def validate(self, config: dict[str, object], credentials: dict[str, object]) -> None:
        select_query(config)
        connection = await self._connect(config, credentials)
        try:
            await connection.fetchval("SELECT 1")
        except Exception as exc:
            raise Unavailable("PostgreSQL source is unavailable") from exc
        finally:
            await connection.close()

    async def preview(
        self, config: dict[str, object], credentials: dict[str, object], limit: int
    ) -> list[dict[str, object]]:
        preview_limit(limit)
        query = select_query(config)
        connection = await self._connect(config, credentials)
        try:
            async with connection.transaction(readonly=True):
                rows = await connection.fetch(query + " LIMIT $1", limit)
            return [{key: json_value(value) for key, value in row.items()} for row in rows]
        except Exception as exc:
            raise Unavailable("PostgreSQL preview could not be read") from exc
        finally:
            await connection.close()
