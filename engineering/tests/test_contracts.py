import pytest
from dataflow_etl.contracts import ContractError, normalize
from dataflow_etl.generator import events


def test_generation_is_deterministic_and_valid() -> None:
    first = list(events(100, 17))
    assert first == list(events(100, 17))
    assert first != list(events(100, 18))
    assert len({row["event_id"] for row in first}) == 100
    assert {normalize(row).event_type for row in first} == {"view", "sale", "return"}
    assert first[6]["order_id"] == first[9]["order_id"]


def test_contract_rejects_bad_versions_and_timestamps() -> None:
    row = next(events(1))
    with pytest.raises(ContractError):
        normalize({**row, "schema_version": 2})
    with pytest.raises(ContractError):
        normalize({**row, "event_time": "2024-01-01"})
    with pytest.raises(ContractError):
        normalize({**row, "amount_cents": -1})


def test_additive_fields_are_ignored() -> None:
    row = next(events(1))
    assert normalize({**row, "future_field": "ignored"}) == normalize(row)
