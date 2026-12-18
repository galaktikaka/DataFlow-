import json

import pytest
from dataflow_etl.generator import events
from dataflow_etl.seed_demo import batches


def test_seed_batches_validate_and_stream(tmp_path):
    path = tmp_path / "demo.ndjson"
    path.write_text("".join(json.dumps(row) + "\n" for row in events(5)), encoding="utf-8")
    assert [len(batch) for batch in batches(path, 2)] == [2, 2, 1]
    path.write_text('{"event_id":"invalid"}\n', encoding="utf-8")
    with pytest.raises(ValueError):
        list(batches(path))
