"""Lookup boundary for source connectors."""

from typing import Protocol

from dataflow.domain.connectors import SourceConnector


class ConnectorRegistry(Protocol):
    def get(self, kind: str) -> SourceConnector: ...
    def kinds(self) -> tuple[str, ...]: ...
