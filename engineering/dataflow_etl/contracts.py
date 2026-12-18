"""Versioned e-commerce event contract and deterministic normalization."""

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from uuid import UUID


class ContractError(ValueError):
    """A record does not satisfy the supported event contract."""


@dataclass(frozen=True)
class Event:
    event_id: str
    event_time: str
    updated_at: str
    source_version: int
    event_type: str
    user_id: str
    session_id: str
    product_id: str
    order_id: str
    quantity: int
    amount_cents: int
    currency: str
    schema_version: int = 1

    def record(self) -> dict[str, object]:
        return asdict(self)


def timestamp(value: object) -> str:
    if not isinstance(value, str):
        raise ContractError("Timestamp must be an ISO 8601 string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError
        return parsed.astimezone(UTC).isoformat(timespec="microseconds")
    except ValueError as exc:
        raise ContractError("Timestamp must include a timezone") from exc


def integer(value: object, field: str, minimum: int, maximum: int) -> int:
    if isinstance(value, str) and value.isdecimal():
        value = int(value)
    if type(value) is not int or not minimum <= value <= maximum:
        raise ContractError(f"Invalid {field}")
    return value


def normalize(row: dict[str, object]) -> Event:
    """Accept additive fields for v1. Reject unknown versions and invalid required fields."""
    version = integer(row.get("schema_version", 1), "schema_version", 1, 1)
    try:
        event_id = str(UUID(str(row["event_id"])))
    except (KeyError, ValueError, TypeError) as exc:
        raise ContractError("Invalid event_id") from exc
    kind = row.get("event_type")
    if kind not in ("view", "sale", "return"):
        raise ContractError("Invalid event_type")
    fields: dict[str, str] = {}
    for key in ("user_id", "session_id", "product_id", "order_id"):
        value = row.get(key, "")
        if not isinstance(value, str) or len(value) > 128 or (key != "order_id" and not value):
            raise ContractError(f"Invalid {key}")
        fields[key] = value
    if kind != "view" and not fields["order_id"]:
        raise ContractError("Order ID is required for sales and returns")
    currency = row.get("currency")
    if currency != "USD":
        raise ContractError("Only USD is supported")
    return Event(
        event_id=event_id,
        event_time=timestamp(row.get("event_time")),
        updated_at=timestamp(row.get("updated_at")),
        source_version=integer(row.get("source_version"), "source_version", 1, 2**64 - 1),
        event_type=str(kind),
        user_id=fields["user_id"],
        session_id=fields["session_id"],
        product_id=fields["product_id"],
        order_id=fields["order_id"],
        quantity=integer(row.get("quantity"), "quantity", 0, 1_000_000),
        amount_cents=integer(row.get("amount_cents"), "amount_cents", 0, 10**15),
        currency="USD",
        schema_version=version,
    )
