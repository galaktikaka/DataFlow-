import asyncio
import unittest
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import UUID, uuid4

from dataflow.application.runs import Runs
from dataflow.domain.errors import Conflict, InvalidInput
from dataflow.domain.pipelines import PipelineRun, RunStatus, cancel_status


class RunStore:
    async def record(self, *args: object) -> None:
        return None

    def __init__(self) -> None:
        self.lock = asyncio.Lock()
        self.rows: dict[tuple[UUID, str], PipelineRun] = {}

    async def require(self, *args: object) -> None:
        return None

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator["RunStore"]:
        async with self.lock:
            yield self

    async def create(
        self, run_id: UUID, workspace_id: UUID, pipeline_id: UUID, user_id: UUID, key: str
    ) -> tuple[PipelineRun, bool]:
        existing = self.rows.get((workspace_id, key))
        if existing:
            if (existing.pipeline_id, existing.created_by) != (pipeline_id, user_id):
                raise Conflict("Key conflict")
            return existing, False
        run = PipelineRun(
            run_id,
            workspace_id,
            pipeline_id,
            user_id,
            key,
            RunStatus.QUEUED,
            datetime.now(UTC),
            None,
        )
        self.rows[workspace_id, key] = run
        return run, True


class RunTests(unittest.IsolatedAsyncioTestCase):
    async def test_duplicate_requests_and_conflicts(self) -> None:
        store = RunStore()
        service = Runs(store.transaction, store)
        user, workspace, pipeline = uuid4(), uuid4(), uuid4()
        first, second = await asyncio.gather(
            service.create(user, workspace, pipeline, "request-1"),
            service.create(user, workspace, pipeline, "request-1"),
        )
        self.assertEqual(first.id, second.id)
        self.assertEqual(first.status, RunStatus.QUEUED)
        with self.assertRaises(Conflict):
            await service.create(user, workspace, uuid4(), "request-1")
        with self.assertRaises(InvalidInput):
            await service.create(user, workspace, pipeline, "invalid key")

    def test_terminal_runs_cannot_be_cancelled(self) -> None:
        with self.assertRaises(Conflict):
            cancel_status(RunStatus.SUCCEEDED)
