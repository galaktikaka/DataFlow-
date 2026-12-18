"""Exercise the API against a migrated, dedicated PostgreSQL database."""

import asyncio
import os
import secrets
from urllib.parse import unquote, urlsplit
from uuid import UUID, uuid4

import httpx
import pytest
import sqlalchemy as sa
from cryptography.fernet import Fernet

from dataflow.api.main import app
from dataflow.infrastructure.persistence.database import get_engine, get_session_factory
from dataflow.infrastructure.persistence.schema import sources, users, workspaces
from dataflow.infrastructure.settings import get_settings

DATABASE_URL = os.environ.get("DATAFLOW_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not DATABASE_URL, reason="Dedicated PostgreSQL test DB required")


async def test_backend_lifecycle(monkeypatch, tmp_path):
    assert DATABASE_URL
    parsed = urlsplit(DATABASE_URL)
    if parsed.scheme != "postgresql+asyncpg" or not parsed.path.endswith("_test"):
        pytest.fail("Integration database name must end in _test")

    monkeypatch.setenv("DATAFLOW_DATABASE_URL", DATABASE_URL)
    monkeypatch.setenv("DATAFLOW_JWT_SECRET", secrets.token_urlsafe(48))
    monkeypatch.setenv("DATAFLOW_CREDENTIAL_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("DATAFLOW_CSV_ROOT", str(tmp_path))
    (tmp_path / "sample.csv").write_text("item,quantity\npen,2\n", encoding="utf-8")
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_session_factory.cache_clear()
    suffix = uuid4().hex
    owner_email = f"owner-{suffix}@example.com"
    viewer_email = f"viewer-{suffix}@example.com"
    outsider_email = f"outsider-{suffix}@example.com"
    password = secrets.token_urlsafe(24)
    workspace_ids = []
    table_name = "test_preview_" + suffix

    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:

            async def register_and_login(email):
                response = await client.post(
                    "/api/v1/auth/register",
                    json={"email": email, "display_name": "Test user", "password": password},
                )
                assert response.status_code == 201, response.text
                response = await client.post(
                    "/api/v1/auth/login", json={"email": email, "password": password}
                )
                assert response.status_code == 200, response.text
                return response.json()

            owner = await register_and_login(owner_email)
            viewer = await register_and_login(viewer_email)
            outsider = await register_and_login(outsider_email)

            def headers(pair):
                return {"Authorization": f"Bearer {pair['access_token']}"}

            response = await client.post(
                "/api/v1/workspaces", headers=headers(owner), json={"name": "Integration"}
            )
            assert response.status_code == 201, response.text
            workspace_id = response.json()["id"]
            workspace_ids.append(workspace_id)
            root = f"/api/v1/workspaces/{workspace_id}"
            response = await client.get(root + "/runs", headers=headers(outsider))
            assert response.status_code == 404
            response = await client.post(
                root + "/members",
                headers=headers(owner),
                json={"email": viewer_email, "role": "viewer"},
            )
            assert response.status_code == 201, response.text
            source_payload = {"name": "CSV", "kind": "csv", "config": {"path": "sample.csv"}}
            response = await client.post(
                root + "/data-sources", headers=headers(viewer), json=source_payload
            )
            assert response.status_code == 403
            response = await client.post(
                root + "/data-sources", headers=headers(owner), json=source_payload
            )
            assert response.status_code == 201, response.text
            source_id = response.json()["id"]
            response = await client.get(
                root + f"/data-sources/{source_id}/preview", headers=headers(viewer)
            )
            assert response.json()["items"] == [{"item": "pen", "quantity": "2"}]
            response = await client.post(
                root + "/data-sources",
                headers=headers(owner),
                json={"name": "Escape", "kind": "csv", "config": {"path": "../outside.csv"}},
            )
            assert response.status_code == 422
            assert parsed.hostname and parsed.username and parsed.password
            monkeypatch.setenv("DATAFLOW_POSTGRES_HOSTS", parsed.hostname)
            get_settings.cache_clear()
            async with get_engine().begin() as connection:
                # The identifier is generated locally from a UUID, never from request data.
                await connection.execute(sa.text(f'CREATE TABLE "{table_name}" (value integer)'))
                await connection.execute(sa.text(f'INSERT INTO "{table_name}" VALUES (42)'))
            pg_password = unquote(parsed.password)
            response = await client.post(
                root + "/data-sources",
                headers=headers(owner),
                json={
                    "name": "PostgreSQL",
                    "kind": "postgres",
                    "config": {
                        "host": parsed.hostname,
                        "port": parsed.port or 5432,
                        "database": parsed.path.lstrip("/"),
                        "table": table_name,
                        "tls": False,
                    },
                    "credentials": {"user": unquote(parsed.username), "password": pg_password},
                },
            )
            assert response.status_code == 201, response.text
            pg_id = UUID(response.json()["id"])
            assert "credentials" not in response.json()
            response = await client.get(
                root + f"/data-sources/{pg_id}/preview", headers=headers(owner)
            )
            assert response.json()["items"] == [{"value": 42}]
            async with get_engine().connect() as connection:
                encrypted = await connection.scalar(
                    sa.select(sources.c.encrypted_credentials).where(sources.c.id == pg_id)
                )
                assert encrypted and pg_password not in encrypted
            response = await client.post(
                root + "/pipelines",
                headers=headers(owner),
                json={"name": "Pipeline", "source_id": source_id},
            )
            assert response.status_code == 201, response.text
            pipeline_id = response.json()["id"]
            response = await client.post(
                root + "/pipelines",
                headers=headers(owner),
                json={"name": "Second", "source_id": source_id},
            )
            assert response.status_code == 201
            second_id = response.json()["id"]
            run_headers = {
                **headers(owner),
                "Idempotency-Key": "concurrent-key",
                "X-Request-ID": "integration-request",
            }
            responses = await asyncio.gather(
                *(
                    client.post(root + f"/pipelines/{pipeline_id}/runs", headers=run_headers)
                    for _ in range(5)
                )
            )
            assert all(response.status_code == 202 for response in responses)
            ids = {response.json()["id"] for response in responses}
            assert len(ids) == 1
            run_id = ids.pop()
            response = await client.post(root + f"/pipelines/{second_id}/runs", headers=run_headers)
            assert response.status_code == 409
            response = await client.post(root + f"/runs/{run_id}/cancel", headers=headers(owner))
            assert response.json()["status"] == "cancelled"
            response = await client.post(root + f"/runs/{run_id}/cancel", headers=headers(owner))
            assert response.json()["status"] == "cancelled"
            response = await client.get(
                root + "/audit-logs?action=run.queued", headers=headers(owner)
            )
            assert response.json()["total"] == 1
            assert response.json()["items"][0]["request_id"] == "integration-request"
            response = await client.get(root + "/audit-logs", headers=headers(viewer))
            assert response.status_code == 403

            refresh_responses = await asyncio.gather(
                *(
                    client.post(
                        "/api/v1/auth/refresh", json={"refresh_token": owner["refresh_token"]}
                    )
                    for _ in range(2)
                )
            )
            assert sorted(response.status_code for response in refresh_responses) == [200, 401]
            rotated = next(
                response.json() for response in refresh_responses if response.status_code == 200
            )
            response = await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": rotated["refresh_token"]}
            )
            assert response.status_code == 401
            response = await client.post(
                "/api/v1/auth/login",
                json={"email": owner_email, "password": {"secret": "must-not-appear"}},
            )
            assert response.status_code == 422
            assert "must-not-appear" not in response.text
            assert response.headers["X-Request-ID"] == response.json()["error"]["request_id"]
    finally:
        try:
            async with get_engine().begin() as connection:
                await connection.execute(sa.text(f'DROP TABLE IF EXISTS "{table_name}"'))
                if workspace_ids:
                    await connection.execute(
                        workspaces.delete().where(
                            workspaces.c.id.in_([UUID(value) for value in workspace_ids])
                        )
                    )
                await connection.execute(
                    users.delete().where(
                        users.c.email.in_([owner_email, viewer_email, outsider_email])
                    )
                )
        finally:
            await get_engine().dispose()
            get_session_factory.cache_clear()
            get_engine.cache_clear()
            get_settings.cache_clear()
