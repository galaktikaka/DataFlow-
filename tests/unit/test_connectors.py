import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from dataflow.domain.errors import InvalidInput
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
            self.assertEqual(await connector.preview({"path": "sample.csv"}, {}, 1), [
                {"id": "1", "name": "Alpha"}
            ])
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

    def test_postgres_identifiers_are_quoted(self) -> None:
        self.assertEqual(
            select_query({"table": "public.orders", "columns": ["id"]}),
            'SELECT "id" FROM "public"."orders"',
        )
        with self.assertRaises(InvalidInput):
            select_query({"table": "orders; DROP TABLE users"})
