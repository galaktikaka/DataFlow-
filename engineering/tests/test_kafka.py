from dataflow_etl.kafka import consume_batch


class Message:
    def __init__(self, value: bytes) -> None:
        self.data = value

    def error(self) -> None:
        return None

    def value(self) -> bytes:
        return self.data


class Consumer:
    def __init__(self) -> None:
        self.committed = False

    def consume(self, **kwargs: object) -> list[Message]:
        return [Message(b'{"event_id":"test"}'), Message(b"invalid")]

    def store_offsets(self, message: Message) -> None:
        pass

    def commit(self, asynchronous: bool) -> None:
        assert not asynchronous
        self.committed = True


def test_offsets_are_committed_only_after_successful_processing() -> None:
    consumer = Consumer()
    batches = consume_batch(consumer, 10)
    batch = next(batches)
    assert len(batch.rows) == 2
    assert "_invalid_kafka_payload_base64" in batch.rows[1]
    assert not consumer.committed
    list(batches)
    assert consumer.committed


def test_failed_processing_does_not_commit() -> None:
    consumer = Consumer()
    batches = consume_batch(consumer, 10)
    next(batches)
    batches.close()
    assert not consumer.committed
