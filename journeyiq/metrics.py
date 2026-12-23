"""User-level funnel, retention and channel metrics."""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
from statistics import mean
from typing import Iterable, Mapping

from .timeutil import parse_timestamp


def _events_by_user(events: Iterable[Mapping[str, object]]) -> dict[str, list[tuple[str, object]]]:
    result: dict[str, list[tuple[str, object]]] = defaultdict(list)
    for row in events:
        user_id = str(row["user_id"])
        result[user_id].append((
            str(row["event_name"]),
            parse_timestamp(str(row["event_time"])),
        ))
    for values in result.values():
        values.sort(key=lambda item: item[1])
    return result


def build_funnel(
    events: Iterable[Mapping[str, object]],
    stages: Iterable[str] = ("landing", "signup", "activated", "purchase"),
) -> list[dict[str, object]]:
    """Count users who reach each event after reaching the previous event."""
    stage_names = list(stages)
    if not stage_names or len(set(stage_names)) != len(stage_names):
        raise ValueError("stages must contain unique event names")

    user_events = _events_by_user(events)
    reached: list[int] = [0] * len(stage_names)

    for values in user_events.values():
        previous_time = None
        for index, stage in enumerate(stage_names):
            candidates = [
                event_time for event_name, event_time in values
                if event_name == stage
                and (previous_time is None or event_time >= previous_time)
            ]
            if not candidates:
                break
            previous_time = candidates[0]
            reached[index] += 1

    output: list[dict[str, object]] = []
    previous_users = None
    for index, stage in enumerate(stage_names):
        users = reached[index]
        conversion = (
            users / previous_users
            if previous_users not in (None, 0)
            else (1.0 if index == 0 and users > 0 else 0.0)
        )
        output.append({
            "step": stage,
            "users": users,
            "conversion_from_previous": conversion,
            "dropoff_from_previous": (
                previous_users - users if previous_users is not None else 0
            ),
        })
        previous_users = users
    return output


def cohort_retention(
    events: Iterable[Mapping[str, object]],
    cohort_event: str = "activated",
    activity_event: str = "active",
    horizons: Iterable[int] = (1, 7, 30),
) -> list[dict[str, object]]:
    """Return exact-calendar-day retention grouped by cohort date."""
    horizon_days = list(horizons)
    if any(day < 0 for day in horizon_days) or len(set(horizon_days)) != len(horizon_days):
        raise ValueError("horizons must be unique non-negative day offsets")

    user_events = _events_by_user(events)
    cohort_users: dict[object, set[str]] = defaultdict(set)
    user_cohort_date: dict[str, object] = {}
    activity_dates: dict[str, set[object]] = {}

    for user_id, values in user_events.items():
        cohort_times = [
            timestamp for name, timestamp in values if name == cohort_event
        ]
        if not cohort_times:
            continue
        cohort_date = min(cohort_times).date()
        cohort_users[cohort_date].add(user_id)
        user_cohort_date[user_id] = cohort_date
        activity_dates[user_id] = {
            timestamp.date()
            for name, timestamp in values if name == activity_event
        }

    output: list[dict[str, object]] = []
    for cohort_date in sorted(cohort_users):
        members = cohort_users[cohort_date]
        for day in horizon_days:
            target_date = cohort_date + timedelta(days=day)
            retained = sum(
                1 for user_id in members
                if target_date in activity_dates.get(user_id, set())
            )
            output.append({
                "cohort_date": cohort_date.isoformat(),
                "day": day,
                "cohort_users": len(members),
                "retained_users": retained,
                "retention_rate": retained / len(members) if members else 0.0,
            })
    return output


def acquisition_summary(
    events: Iterable[Mapping[str, object]],
    conversion_event: str = "activated",
) -> list[dict[str, object]]:
    by_user: dict[str, dict[str, object]] = {}
    for row in events:
        user_id = str(row["user_id"])
        if user_id not in by_user:
            by_user[user_id] = {
                "channel": str(row.get("channel", "unknown")),
                "converted": False,
            }
        if row["event_name"] == conversion_event:
            by_user[user_id]["converted"] = True

    by_channel: dict[str, list[bool]] = defaultdict(list)
    for user in by_user.values():
        by_channel[str(user["channel"])].append(bool(user["converted"]))

    output = []
    for channel, values in sorted(by_channel.items()):
        count = len(values)
        conversions = sum(values)
        output.append({
            "channel": channel,
            "users": count,
            "activated_users": conversions,
            "activation_rate": conversions / count if count else 0.0,
        })
    return output
