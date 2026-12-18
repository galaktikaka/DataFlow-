import os
import unittest

from dataflow.infrastructure.readiness import readiness

DATABASE_URL = os.environ.get("DATAFLOW_TEST_DATABASE_URL")


@unittest.skipUnless(DATABASE_URL, "A dedicated PostgreSQL test database is required")
class PostgresReadinessTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_postgres_query(self) -> None:
        status, body = await readiness(DATABASE_URL)
        self.assertEqual(status, 200)
        self.assertEqual(body["database"], "connected")
