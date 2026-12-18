from uuid import uuid4

import httpx
import pytest

from dataflow.domain.errors import Unavailable
from dataflow.infrastructure.engineering import AirflowDispatcher, ClickHouseAnalytics
from dataflow.infrastructure.settings import Settings


async def test_dispatch_retries_same_airflow_run_on_conflict(monkeypatch) -> None:
    requests = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(409)

    original = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: original(transport=httpx.MockTransport(handle), **kwargs),
    )
    settings = Settings(
        _env_file=None,
        engineering_enabled=True,
        airflow_url="http://airflow",
        airflow_user="test",
        airflow_password="test-only",
    )
    workspace, run = uuid4(), uuid4()
    dispatcher = AirflowDispatcher(settings)
    assert await dispatcher.dispatch(workspace, run) == f"dataflow__{run}"
    assert await dispatcher.dispatch(workspace, run) == f"dataflow__{run}"
    assert requests[0].content == requests[1].content
    assert str(requests[0].url).endswith("/api/v1/dags/dataflow_ecommerce/dagRuns")


async def test_analytics_binds_workspace_and_pipeline(monkeypatch) -> None:
    requests = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"data": [{"net_cents": 10}]})

    original = httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: original(transport=httpx.MockTransport(handle), **kwargs),
    )
    settings = Settings(
        _env_file=None,
        engineering_enabled=True,
        clickhouse_url="http://clickhouse",
        clickhouse_user="test",
        clickhouse_password="test-only",
    )
    workspace, pipeline = uuid4(), uuid4()
    result = await ClickHouseAnalytics(settings).query("revenue", workspace, pipeline, 10, 0)
    assert result == [{"net_cents": 10}]
    assert requests[0].url.params["param_workspace"] == str(workspace)
    assert requests[0].url.params["param_pipeline"] == str(pipeline)
    assert str(workspace).encode() not in requests[0].content


async def test_dispatch_requires_configuration() -> None:
    settings = Settings(_env_file=None, engineering_enabled=False)
    with pytest.raises(Unavailable):
        await AirflowDispatcher(settings).dispatch(uuid4(), uuid4())
