"""Opt-in end-to-end API → Airflow → dbt → analytics test on an isolated stack."""

import os
import time
from uuid import uuid4

import httpx
import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("DATAFLOW_E2E_TESTS") != "1",
    reason="An isolated running DataFlow engineering stack is required",
)


def test_api_full_and_incremental() -> None:
    base = os.environ["DATAFLOW_TEST_API_URL"].rstrip("/") + "/api/v1"
    sample = os.environ["DATAFLOW_TEST_SAMPLE_PATH"]
    email = f"dataflow-e2e-{uuid4().hex}@example.com"
    password = uuid4().hex
    with httpx.Client(base_url=base + "/", timeout=30) as client:

        def post(path: str, **kwargs):
            response = client.post(path, **kwargs)
            response.raise_for_status()
            return response.json()

        post(
            "auth/register",
            json={"email": email, "display_name": "Synthetic test", "password": password},
        )
        token = post("auth/login", json={"email": email, "password": password})["access_token"]
        client.headers["Authorization"] = f"Bearer {token}"
        workspace = post("workspaces", json={"name": "Synthetic E2E"})["id"]
        root = f"workspaces/{workspace}"
        source = post(
            root + "/data-sources",
            json={"name": "Synthetic events", "kind": "json", "config": {"path": sample}},
        )["id"]
        pipeline = post(
            root + "/pipelines", json={"name": "Synthetic pipeline", "source_id": source}
        )["id"]
        for mode in ("full", "incremental", "incremental"):
            run = post(
                root + f"/pipelines/{pipeline}/runs",
                headers={"Idempotency-Key": str(uuid4())},
            )["id"]
            execution = post(root + f"/runs/{run}/execute", json={"mode": mode})
            assert post(root + f"/runs/{run}/execute", json={"mode": mode}) == execution
            deadline = time.monotonic() + 600
            while time.monotonic() < deadline:
                response = client.get(root + f"/runs/{run}")
                response.raise_for_status()
                status = response.json()["status"]
                if status in {"succeeded", "failed", "cancelled"}:
                    break
                time.sleep(3)
            assert status == "succeeded", f"Run {run} ended or timed out with status {status}"
            assert post(root + f"/runs/{run}/execute", json={"mode": mode}) == execution
            lineage = client.get(root + f"/runs/{run}/lineage")
            lineage.raise_for_status()
            if mode == "full":
                assert lineage.json()["items"]
        analytics = client.get(root + "/analytics/sales", params={"pipeline_id": pipeline})
        analytics.raise_for_status()
        assert analytics.json()["items"]
