"""Bounded HTTP adapters for Airflow and ClickHouse."""

from uuid import UUID

import httpx

from dataflow.application.engineering import METRICS
from dataflow.domain.errors import InvalidInput, Unavailable
from dataflow.infrastructure.settings import Settings


class AirflowDispatcher:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def dispatch(self, workspace: UUID, run: UUID) -> str:
        cfg = self.settings
        if (
            not cfg.engineering_enabled
            or not cfg.airflow_url
            or not cfg.airflow_user
            or not cfg.airflow_password
        ):
            raise Unavailable("Airflow is not configured")
        dag_run = f"dataflow__{run}"
        try:
            async with httpx.AsyncClient(timeout=15, trust_env=False) as client:
                response = await client.post(
                    cfg.airflow_url.rstrip("/") + "/api/v1/dags/dataflow_ecommerce/dagRuns",
                    auth=(cfg.airflow_user, cfg.airflow_password.get_secret_value()),
                    json={
                        "dag_run_id": dag_run,
                        "conf": {"workspace_id": str(workspace), "run_id": str(run)},
                    },
                )
                if response.status_code != 409:
                    response.raise_for_status()
        except httpx.HTTPError as exc:
            raise Unavailable("Airflow dispatch failed; retry the same run") from exc
        return dag_run


class ClickHouseAnalytics:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def query(
        self, metric: str, workspace: UUID, pipeline: UUID, limit: int, offset: int
    ) -> list[dict[str, object]]:
        cfg = self.settings
        if metric not in METRICS:
            raise InvalidInput("Unknown metric")
        if (
            not cfg.engineering_enabled
            or not cfg.clickhouse_url
            or not cfg.clickhouse_user
            or not cfg.clickhouse_password
        ):
            raise Unavailable("ClickHouse is not configured")
        order = "day DESC, product_id" if metric == "popularity" else "day DESC"
        query = (
            f"SELECT * FROM dataflow.gold_{metric} "
            "WHERE workspace_id = {workspace:UUID} AND pipeline_id = {pipeline:UUID} "
            f"ORDER BY {order} LIMIT {{limit:UInt32}} OFFSET {{offset:UInt64}} FORMAT JSON"
        )
        try:
            async with httpx.AsyncClient(timeout=30, trust_env=False) as client:
                response = await client.post(
                    cfg.clickhouse_url,
                    params={
                        "param_workspace": str(workspace),
                        "param_pipeline": str(pipeline),
                        "param_limit": limit,
                        "param_offset": offset,
                    },
                    auth=(cfg.clickhouse_user, cfg.clickhouse_password.get_secret_value()),
                    content=query.encode(),
                )
                response.raise_for_status()
                rows = response.json()["data"]
                if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
                    raise ValueError("Invalid analytics response")
                return rows
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            raise Unavailable("Analytics are unavailable") from exc
