# ADR 0008 — Versioned e-commerce events

## Status

Accepted for the demonstration domain.

## Decision

Use a typed v1 event contract with UUID identity, UTC timestamps, integer cents and a source version. Retain original input in Bronze. Accept additive fields and reject unsupported versions into the dead-letter store. Deduplicate Silver by workspace, pipeline and event ID using the highest source version.

## Consequences

Breaking changes require an explicit normalizer and compatible migrations. Equal versions must describe identical events. A source must advance its update watermark when changing a record. The current contract supports USD and view, sale and return events.
