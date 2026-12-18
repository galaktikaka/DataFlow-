import ssl
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dataflow.domain.errors import InvalidInput, Unavailable
from dataflow.infrastructure.connectors.csv_file import CsvConnector
from dataflow.infrastructure.connectors.postgres import select_query
from dataflow.infrastructure.connectors.rest import RestConnector


class ConnectorTests(unittest.IsolatedAsyncioTestCase):
    async def test_csv_is_bounded_and_confined(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sample.csv").write_text("id,name\n1,Alpha\n2,Beta\n", encoding="utf-8")
            connector = CsvConnector(directory)
            await connector.validate({"path": "sample.csv"}, {})
            self.assertEqual(
                await connector.preview({"path": "sample.csv"}, {}, 1),
                [{"id": "1", "name": "Alpha"}],
            )
            with self.assertRaises(InvalidInput):
                await connector.preview({"path": "../outside.csv"}, {}, 1)
            with self.assertRaises(InvalidInput):
                await connector.preview({"path": "sample.csv"}, {}, 101)

    async def test_rest_rejects_private_addresses_and_redirect_prone_urls(self) -> None:
        connector = RestConnector()
        with self.assertRaises(InvalidInput):
            await connector.validate({"url": "http://example.com"}, {})
        addresses = [(2, 1, 6, "", ("127.0.0.1", 443))]
        with patch("socket.getaddrinfo", return_value=addresses), self.assertRaises(InvalidInput):
            await connector.validate({"url": "https://example.com"}, {})

    async def test_rest_preview_pins_address_and_bounds_rows(self) -> None:
        addresses = [(2, 1, 6, "", ("8.8.8.8", 443))]
        with (
            patch("socket.getaddrinfo", return_value=addresses),
            patch("socket.create_connection") as connect,
            patch("ssl.create_default_context") as tls,
            patch("http.client.HTTPConnection") as http,
        ):
            response = http.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = b'[{"id": 1}, {"id": 2}]'
            result = await RestConnector().preview({"url": "https://example.com/data"}, {}, 1)
            self.assertEqual(result, [{"id": 1}])
            connect.assert_called_once_with(("8.8.8.8", 443), timeout=5)
            self.assertEqual(tls.return_value.minimum_version, ssl.TLSVersion.TLSv1_2)
            tls.return_value.wrap_socket.assert_called_once_with(
                connect.return_value, server_hostname="example.com"
            )

    async def test_rest_rejects_redirects_and_oversized_responses(self) -> None:
        addresses = [(2, 1, 6, "", ("8.8.8.8", 443))]
        with (
            patch("socket.getaddrinfo", return_value=addresses),
            patch("socket.create_connection"),
            patch("ssl.create_default_context"),
            patch("http.client.HTTPConnection") as http,
        ):
            response = http.return_value.getresponse.return_value
            response.status = 302
            with self.assertRaises(Unavailable):
                await RestConnector().validate({"url": "https://example.com"}, {})
            response.status = 200
            response.read.return_value = b"x" * 1_048_577
            with self.assertRaises(InvalidInput):
                await RestConnector().validate({"url": "https://example.com"}, {})

    def test_postgres_identifiers_are_quoted(self) -> None:
        self.assertEqual(
            select_query({"table": "public.orders", "columns": ["id"]}),
            'SELECT "id" FROM "public"."orders"',
        )
        with self.assertRaises(InvalidInput):
            select_query({"table": "orders; DROP TABLE users"})
