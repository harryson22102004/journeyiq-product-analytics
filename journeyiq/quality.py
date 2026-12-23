"""Event-level validation and quarantine; nothing is silently discarded."""

from __future__ import annotations

from collections import Counter
from datetime import timedelta
from typing import Iterable, Mapping

from .timeutil import parse_timestamp

REQUIRED_FIELDS = ("event_id", "user_id", "event_name", "event_time", "received_at")


def _missing(value: object) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def audit_events(events: Iterable[Mapping[str, object]]) -> dict[str, int]:
    rows = list(events)
    counts = Counter()
    seen: set[str] = set()

    for row in rows:
        if any(_missing(row.get(field)) for field in REQUIRED_FIELDS):
            counts["missing_required_fields"] += 1

        event_id = str(row.get("event_id", "")).strip()
        if event_id:
            if event_id in seen:
                counts["duplicate_event_ids"] += 1
            else:
                seen.add(event_id)

        try:
            event_time = parse_timestamp(str(row.get("event_time", "")))
            received_at = parse_timestamp(str(row.get("received_at", "")))
        except (TypeError, ValueError):
            counts["invalid_timestamps"] += 1
            continue

        if received_at - event_time > timedelta(hours=24):
            counts["late_arrivals_over_24h"] += 1

    return {
        "rows": len(rows),
        "duplicate_event_ids": counts["duplicate_event_ids"],
        "missing_required_fields": counts["missing_required_fields"],
        "invalid_timestamps": counts["invalid_timestamps"],
        "late_arrivals_over_24h": counts["late_arrivals_over_24h"],
    }


def clean_events(
    events: Iterable[Mapping[str, object]],
) -> tuple[list[dict[str, object]], list[dict[str, object]], dict[str, int]]:
    """Keep the first valid event ID and return all rejected rows with reasons."""
    raw_rows = list(events)
    seen: set[str] = set()
    accepted: list[dict[str, object]] = []
    rejected: list[dict[str, object]] = []

    for source in raw_rows:
        row = dict(source)
        reasons: list[str] = []

        for field in REQUIRED_FIELDS:
            if _missing(row.get(field)):
                reasons.append(f"missing_{field}")

        event_id = str(row.get("event_id", "")).strip()
        if event_id and event_id in seen:
            reasons.append("duplicate_event_id")

        try:
            parse_timestamp(str(row.get("event_time", "")))
            parse_timestamp(str(row.get("received_at", "")))
        except (TypeError, ValueError):
            reasons.append("invalid_timestamp")

        raw_value = row.get("value", "0")
        try:
            row["value"] = float(raw_value)
        except (TypeError, ValueError):
            reasons.append("invalid_value")

        if reasons:
            rejected.append({"row": row, "reasons": sorted(set(reasons))})
            continue

        seen.add(event_id)
        accepted.append(row)

    report = audit_events(raw_rows)
    report["accepted_rows"] = len(accepted)
    report["rejected_rows"] = len(rejected)
    report["acceptance_rate"] = (
        len(accepted) / len(raw_rows) if raw_rows else 0.0
    )
    return accepted, rejected, report
