"""Deterministic, streaming synthetic e-commerce data generation."""

import argparse
import json
import random
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5


def events(count: int, seed: int = 42) -> Iterator[dict[str, object]]:
    if count < 0:
        raise ValueError("count must be nonnegative")
    rng = random.Random(seed)
    start = datetime(2024, 1, 1, tzinfo=UTC)
    for index in range(count):
        group, position = divmod(index, 10)
        # One session per group. Returns reference the first sale in that group.
        if position == 0:
            product = f"product-{rng.randrange(1, 1001)}"
            price = rng.randrange(100, 100_001)
            user = f"user-{rng.randrange(1, 100_001)}"
            quantity = rng.randrange(1, 5)
        kind = "view" if position < 6 else "sale" if position < 9 else "return"
        at = (start + timedelta(seconds=index)).isoformat()
        order = "" if kind == "view" else f"order-{group}-{6 if kind == 'return' else position}"
        yield {
            "event_id": str(uuid5(NAMESPACE_URL, f"dataflow:{seed}:{index}")),
            "event_time": at,
            "updated_at": at,
            "source_version": 1,
            "event_type": kind,
            "user_id": user,
            "session_id": f"session-{group}",
            "product_id": product,
            "order_id": order,
            "quantity": 0 if kind == "view" else quantity,
            "amount_cents": 0 if kind == "view" else price * quantity,
            "currency": "USD",
            "schema_version": 1,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, choices=(10_000, 100_000, 1_000_000), required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation protects existing datasets.
    with args.output.open("x", encoding="utf-8") as handle:
        for row in events(args.count, args.seed):
            handle.write(json.dumps(row, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
