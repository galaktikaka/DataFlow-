CREATE DATABASE IF NOT EXISTS dataflow;
CREATE TABLE IF NOT EXISTS dataflow.silver_events
(
    workspace_id UUID,
    pipeline_id UUID,
    event_id UUID,
    event_time DateTime64(6, 'UTC'),
    updated_at DateTime64(6, 'UTC'),
    source_version UInt64,
    event_type LowCardinality(String),
    user_id String,
    session_id String,
    product_id String,
    order_id String,
    quantity UInt32,
    amount_cents UInt64,
    currency LowCardinality(String),
    schema_version UInt16
)
ENGINE = ReplacingMergeTree(source_version)
PARTITION BY cityHash64(workspace_id, pipeline_id, event_id) % 16
ORDER BY (workspace_id, pipeline_id, event_id);
