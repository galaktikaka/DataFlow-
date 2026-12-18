"""At-least-once Kafka microbatches with explicit offset commits."""

import base64
import json
from collections.abc import Iterator
from typing import Any

from dataflow_etl.engine import Batch


def consume_batch(consumer: Any, size: int, timeout: float = 5) -> Iterator[Batch]:
    messages = consumer.consume(num_messages=size, timeout=timeout)
    rows: list[dict[str, object]] = []
    for message in messages:
        if message.error():
            raise RuntimeError("Kafka consumer returned an error")
        try:
            value = json.loads(message.value())
            if not isinstance(value, dict):
                raise ValueError
        except (ValueError, TypeError, UnicodeError):
            value = {
                "_invalid_kafka_payload_base64": base64.b64encode(message.value() or b"").decode()
            }
        rows.append(value)
    if rows:
        yield Batch(rows, None)
    # The caller must exhaust this iterator only after durable writes succeed.
    if rows:
        for message in messages:
            consumer.store_offsets(message=message)
        offsets = consumer.commit(asynchronous=False)
        if offsets and any(partition.error for partition in offsets):
            raise RuntimeError("Kafka offset commit failed")
