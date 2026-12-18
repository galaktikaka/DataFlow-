"""Composition of available source adapters."""

from dataflow.domain.connectors import SourceConnector
from dataflow.domain.errors import InvalidInput
from dataflow.infrastructure.connectors.csv_file import CsvConnector
from dataflow.infrastructure.connectors.engineering import JsonConnector, RuntimeConnector
from dataflow.infrastructure.connectors.postgres import PostgresConnector
from dataflow.infrastructure.connectors.rest import RestConnector
from dataflow.infrastructure.settings import get_settings


class Registry:
    def __init__(self, connectors: tuple[SourceConnector, ...]) -> None:
        self._connectors = {connector.kind: connector for connector in connectors}

    def get(self, kind: str) -> SourceConnector:
        if kind not in self._connectors:
            raise InvalidInput("Unsupported connector type")
        return self._connectors[kind]

    def kinds(self) -> tuple[str, ...]:
        return tuple(sorted(self._connectors))


def connector_registry() -> Registry:
    settings = get_settings()
    hosts = {host.strip() for host in settings.postgres_hosts.split(",") if host.strip()}
    connectors: tuple[SourceConnector, ...] = (
        CsvConnector(settings.csv_root),
        PostgresConnector(hosts),
        RestConnector(),
    )
    if settings.engineering_enabled:
        connectors += (
            JsonConnector(settings.csv_root),
            RuntimeConnector("s3"),
            RuntimeConnector("kafka"),
        )
    return Registry(connectors)
