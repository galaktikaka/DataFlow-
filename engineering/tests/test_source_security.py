import socket

import pytest
from dataflow_etl.sources import rest_rows, table_identifier


@pytest.mark.parametrize(
    "url",
    [
        "http://example.com/events",
        "https://example.com:8443/events",
        "https://user@example.com/events",
        "https://example.com/events?token=secret",
        "https://example.com/events#fragment",
        "https://other.example/events",
    ],
)
def test_rest_rejects_unapproved_urls(url):
    with pytest.raises(ValueError):
        list(rest_rows(url, {"example.com"}, {}))


def test_rest_rejects_private_dns_before_connect(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(0, 0, 0, "", ("127.0.0.1", 443))])

    def unexpected(*args, **kwargs):
        pytest.fail("Must not connect to a private address")

    monkeypatch.setattr(socket, "create_connection", unexpected)
    with pytest.raises(ValueError, match="public"):
        list(rest_rows("https://example.com/events", {"example.com"}, {}))


def test_table_identifier_rejects_sql():
    with pytest.raises(ValueError):
        table_identifier("events; DROP TABLE users")


def test_postgres_projection_requires_safe_cursor_columns():
    from dataflow_etl.sources import select_columns

    assert select_columns(None) == "*"
    assert select_columns(["event_id", "updated_at"]) == '"event_id", "updated_at"'
    with pytest.raises(ValueError):
        select_columns(["event_id"])
    with pytest.raises(ValueError):
        select_columns(["event_id", "updated_at", "x; DROP TABLE users"])
