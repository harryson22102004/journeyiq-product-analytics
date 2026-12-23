"""Seeded synthetic event generator with controllable instrumentation defects."""

from __future__ import annotations

import argparse
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .pipeline import run_pipeline, write_pipeline


CHANNELS = ("organic", "paid_social", "referral", "direct")
DEVICES = ("mobile", "desktop")


def _iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds")


def generate_events(
    users: int = 1000,
    seed: int = 42,
    duplicate_rate: float = 0.004,
    missing_field_rate: float = 0.002,
    late_arrival_rate: float = 0.006,
) -> list[dict[str, object]]:
    if users < 1:
        raise ValueError("users must be at least 1")
    for label, rate in (
        ("duplicate_rate", duplicate_rate),
        ("missing_field_rate", missing_field_rate),
        ("late_arrival_rate", late_arrival_rate),
    ):
        if not 0.0 <= rate <= 1.0:
            raise ValueError(f"{label} must be between 0 and 1")

    rng = random.Random(seed)
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    rows: list[dict[str, object]] = []
    event_counter = 0

    def add_event(
        user_id: str,
        event_name: str,
        event_time: datetime,
        channel: str,
        device: str,
        value: float = 0.0,
    ) -> None:
        nonlocal event_counter
        event_counter += 1
        delay = timedelta(seconds=rng.randint(1, 90))
        if rng.random() < late_arrival_rate:
            delay += timedelta(hours=rng.randint(25, 60))
        rows.append({
            "event_id": f"evt_{event_counter:08d}",
            "user_id": user_id,
            "event_name": event_name,
            "event_time": _iso(event_time),
            "received_at": _iso(event_time + delay),
            "channel": channel,
            "device": device,
            "country": rng.choice(("IN", "US", "GB", "DE")),
            "value": round(value, 2),
        })

    channel_signup = {
        "organic": 0.56,
        "paid_social": 0.49,
        "referral": 0.66,
        "direct": 0.59,
    }
    channel_activation = {
        "organic": 0.68,
        "paid_social": 0.61,
        "referral": 0.73,
        "direct": 0.70,
    }

    for index in range(users):
        user_id = f"user_{index + 1:06d}"
        channel = rng.choice(CHANNELS)
        device = rng.choice(DEVICES)
        joined = start + timedelta(days=rng.randrange(0, 15))
        add_event(user_id, "landing", joined, channel, device)

        signed_up = rng.random() < channel_signup[channel]
        activated = signed_up and rng.random() < channel_activation[channel]
        if signed_up:
            add_event(user_id, "signup", joined + timedelta(minutes=rng.randint(1, 8)),
                      channel, device)
        if activated:
            activation_time = joined + timedelta(minutes=rng.randint(9, 25))
            add_event(user_id, "activated", activation_time, channel, device)

            if rng.random() < 0.22:
                add_event(user_id, "purchase", activation_time + timedelta(minutes=5),
                          channel, device, value=rng.uniform(8.0, 180.0))

            for day, probability in ((1, 0.64), (7, 0.43), (30, 0.29)):
                if rng.random() < probability:
                    add_event(
                        user_id,
                        "active",
                        activation_time + timedelta(days=day, minutes=rng.randint(0, 300)),
                        channel,
                        device,
                    )

    original_rows = list(rows)
    duplicate_count = round(len(original_rows) * duplicate_rate)
    if duplicate_count:
        for row in rng.sample(original_rows, min(duplicate_count, len(original_rows))):
            rows.append(dict(row))

    missing_count = round(len(original_rows) * missing_field_rate)
    if missing_count:
        candidates = rng.sample(original_rows, min(missing_count, len(original_rows)))
        for index, row in enumerate(candidates):
            broken = dict(row)
            broken["event_id"] = ""
            broken["event_name"] = "unidentified"
            rows.append(broken)

    rng.shuffle(rows)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate and analyse a synthetic product event stream.")
    parser.add_argument("--users", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=Path("artifacts"))
    args = parser.parse_args()

    events = generate_events(users=args.users, seed=args.seed)
    result = run_pipeline(events)
    write_pipeline(result, args.output)
    print(f"Generated {len(events):,} raw rows for {args.users:,} users.")
    print(
        f"Accepted {result['quality']['accepted_rows']:,}; "
        f"quarantined {result['quality']['rejected_rows']:,}; "
        f"reconstructed {result['session_count']:,} sessions."
    )
    print(f"Wrote analysis outputs to {args.output}")


if __name__ == "__main__":
    main()
