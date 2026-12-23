"""Session reconstruction using a fixed inactivity threshold."""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
from typing import Iterable, Mapping

from .timeutil import parse_timestamp


def attach_sessions(
    events: Iterable[Mapping[str, object]],
    inactivity_minutes: int = 30,
) -> list[dict[str, object]]:
    if inactivity_minutes < 1:
        raise ValueError("inactivity_minutes must be positive")

    by_user: dict[str, list[dict[str, object]]] = defaultdict(list)
    for source in events:
        row = dict(source)
        user_id = str(row.get("user_id", "")).strip()
        if not user_id:
            raise ValueError("sessionisation requires a user_id")
        row["_parsed_event_time"] = parse_timestamp(str(row["event_time"]))
        by_user[user_id].append(row)

    result: list[dict[str, object]] = []
    gap = timedelta(minutes=inactivity_minutes)
    for user_id in sorted(by_user):
        ordered = sorted(
            by_user[user_id],
            key=lambda row: (row["_parsed_event_time"], str(row.get("event_id", ""))),
        )
        session_number = 0
        previous_time = None
        for row in ordered:
            current_time = row["_parsed_event_time"]
            if previous_time is None or current_time - previous_time > gap:
                session_number += 1
            row.pop("_parsed_event_time")
            row["session_number"] = session_number
            row["session_id"] = f"{user_id}:{session_number}"
            result.append(row)
            previous_time = current_time

    return result
