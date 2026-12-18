# E-commerce event contract

Each record contains event_id (UUID), event_time and updated_at (timezone-aware ISO 8601), source_version (positive integer), event_type (view, sale or return), user_id, session_id, product_id, order_id, quantity, amount_cents, currency and schema_version.

The v1 currency is USD. Sale and return records require an order ID. Amounts are nonnegative integer cents. The event ID is stable across revisions and source_version must increase when a record changes. A version must identify a single immutable payload. View records may omit order_id.

Unknown additive fields are accepted and discarded during normalization. Unsupported schema versions are rejected. Breaking changes require a new contract and explicit migration. The raw record remains available in Bronze.

Generate synthetic NDJSON from the repository root with `PYTHONPATH=engineering .venv/bin/python -m dataflow_etl.generator --count 10000 --seed 42 --output data/events.ndjson`. Output creation is exclusive to protect existing files. The generator is deterministic for the same seed and count.
