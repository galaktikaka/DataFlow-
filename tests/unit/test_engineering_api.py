from datetime import UTC, datetime, timedelta

import pytest

from dataflow.application.engineering import validate_options
from dataflow.domain.errors import InvalidInput
from dataflow.infrastructure.connectors.engineering import JsonConnector, RuntimeConnector


def test_execution_options_require_explicit_backfill_range() -> None:
    now = datetime.now(UTC)
    options = validate_options("backfill", 100, now - timedelta(days=1), now, 30)
    assert options["mode"] == "backfill"
    with pytest.raises(InvalidInput):
        validate_options("backfill", 100, now, now - timedelta(days=1), 30)
    with pytest.raises(InvalidInput):
        validate_options("full", 100, now, now, 30)
    with pytest.raises(InvalidInput):
        validate_options("incremental", 0, None, None, 30)


async def test_runtime_connectors_reject_cross_namespace_inputs() -> None:
    await RuntimeConnector("s3").validate({"key": "events/file.ndjson"}, {})
    await RuntimeConnector("kafka").validate({"topic": "events"}, {})
    with pytest.raises(InvalidInput):
        await RuntimeConnector("s3").validate({"key": "../other"}, {})
    with pytest.raises(InvalidInput):
        await RuntimeConnector("kafka").validate({"topic": "other.workspace"}, {})


async def test_json_connector_confines_paths_and_reads_ndjson(tmp_path) -> None:
    (tmp_path / "events.ndjson").write_text('{"value":1}\n{"value":2}\n')
    connector = JsonConnector(str(tmp_path))
    await connector.validate({"path": "events.ndjson"}, {})
    assert await connector.preview({"path": "events.ndjson"}, {}, 1) == [{"value": 1}]
    with pytest.raises(InvalidInput):
        await connector.validate({"path": "../outside.json"}, {})
