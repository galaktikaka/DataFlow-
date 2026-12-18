import unittest
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import UUID, uuid4

from dataflow.application.pipelines import Pipelines
from dataflow.domain.errors import InvalidInput
from dataflow.domain.pipelines import Pipeline, RunStatus, cancel_status


class PipelineStore:
    async def record(self, *args: object) -> None:
        return None

    async def require(self, *args: object) -> None:
        return None

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator["PipelineStore"]:
        yield self

    async def create(
        self, pipeline_id: UUID, workspace_id: UUID, name: str, source_id: UUID
    ) -> Pipeline:
        return Pipeline(pipeline_id, workspace_id, name, source_id, 1, datetime.now(UTC))


class PipelineTests(unittest.IsolatedAsyncioTestCase):
    async def test_create_validates_name(self) -> None:
        store = PipelineStore()
        service = Pipelines(store.transaction, store)
        user, workspace, source = uuid4(), uuid4(), uuid4()
        pipeline = await service.create(user, workspace, " Orders ", source)
        self.assertEqual(pipeline.name, "Orders")
        self.assertEqual(pipeline.source_id, source)
        with self.assertRaises(InvalidInput):
            await service.create(user, workspace, " ", source)

    def test_only_queued_runs_can_be_cancelled(self) -> None:
        self.assertEqual(cancel_status(RunStatus.QUEUED), RunStatus.CANCELLED)
        self.assertEqual(cancel_status(RunStatus.CANCELLED), RunStatus.CANCELLED)
