import unittest

from dataflow.infrastructure.readiness import readiness


class ReadinessTests(unittest.IsolatedAsyncioTestCase):
    async def test_lite_without_database(self) -> None:
        status, body = await readiness(None)
        self.assertEqual(status, 200)
        self.assertEqual(body, {"status": "ready", "database": "not_configured"})

    async def test_connected_database(self) -> None:
        async def probe(url: str) -> None:
            self.assertEqual(url, "postgresql://example")

        status, body = await readiness("postgresql://example", probe)
        self.assertEqual(status, 200)
        self.assertEqual(body["database"], "connected")

    async def test_database_failure_does_not_expose_secrets(self) -> None:
        async def probe(url: str) -> None:
            raise OSError(url)

        status, body = await readiness("postgresql://secret", probe)
        self.assertEqual(status, 503)
        self.assertEqual(body, {"status": "unavailable", "database": "unreachable"})
        self.assertNotIn("secret", str(body))
