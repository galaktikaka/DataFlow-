"""HTTPS JSON source with DNS pinning and bounded responses."""

import asyncio
import http.client
import ipaddress
import json
import socket
import ssl
from urllib.parse import urlsplit

from dataflow.domain.connectors import preview_limit
from dataflow.domain.errors import InvalidInput, Unavailable

MAX_BYTES = 1_048_576


class RestConnector:
    kind = "rest"
    config_fields = frozenset({"url"})
    credential_fields = frozenset({"authorization", "x-api-key"})

    def _fetch(self, config: dict[str, object], credentials: dict[str, object]) -> object:
        url = config.get("url")
        if not isinstance(url, str):
            raise InvalidInput("REST source requires an HTTPS URL")
        try:
            parsed = urlsplit(url)
            host = parsed.hostname
            port = parsed.port
        except ValueError as exc:
            raise InvalidInput("Invalid HTTPS URL") from exc
        if (
            parsed.scheme != "https"
            or not host
            or port not in (None, 443)
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or any(char in url for char in "\r\n")
        ):
            raise InvalidInput("REST URL must be HTTPS without credentials, query or fragment")
        headers: dict[str, str] = {"Host": host, "Accept": "application/json"}
        for key, value in credentials.items():
            if (
                key.lower() not in {"authorization", "x-api-key"}
                or not isinstance(value, str)
                or "\r" in value
                or "\n" in value
            ):
                raise InvalidInput("Unsupported REST credential header")
            headers[key] = value
        try:
            addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            ips = {entry[4][0] for entry in addresses}
            if not ips or any(not ipaddress.ip_address(ip).is_global for ip in ips):
                raise InvalidInput("REST host must resolve to public addresses")
            # Connect to the checked address while retaining the hostname for TLS verification.
            raw = socket.create_connection((sorted(ips)[0], 443), timeout=5)
            try:
                tls = ssl.create_default_context()
                tls.minimum_version = ssl.TLSVersion.TLSv1_2
                secured = tls.wrap_socket(raw, server_hostname=host)
            except BaseException:
                raw.close()
                raise
            connection = http.client.HTTPConnection(host, timeout=5)
            connection.sock = secured
            try:
                connection.request("GET", parsed.path or "/", headers=headers)
                response = connection.getresponse()
                if not 200 <= response.status < 300:
                    raise Unavailable("REST source returned an unsuccessful status")
                content = response.read(MAX_BYTES + 1)
            finally:
                connection.close()
            if len(content) > MAX_BYTES:
                raise InvalidInput("REST response exceeds the preview size limit")
            return json.loads(content)
        except (InvalidInput, Unavailable):
            raise
        except (OSError, ValueError, http.client.HTTPException) as exc:
            raise Unavailable("REST source could not be read as JSON") from exc

    @staticmethod
    def _rows(payload: object) -> list[dict[str, object]]:
        rows = payload.get("items") if isinstance(payload, dict) else payload
        if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
            raise InvalidInput("REST source must return an array of objects or an items array")
        return rows

    async def validate(self, config: dict[str, object], credentials: dict[str, object]) -> None:
        self._rows(await asyncio.to_thread(self._fetch, config, credentials))

    async def preview(
        self, config: dict[str, object], credentials: dict[str, object], limit: int
    ) -> list[dict[str, object]]:
        preview_limit(limit)
        return self._rows(await asyncio.to_thread(self._fetch, config, credentials))[:limit]
