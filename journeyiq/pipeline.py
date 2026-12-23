"""Orchestration and deterministic artifact writing."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Iterable, Mapping

from .metrics import acquisition_summary, build_funnel, cohort_retention
from .quality import clean_events
from .sessions import attach_sessions


def run_pipeline(
    events: Iterable[Mapping[str, object]],
    funnel_stages: tuple[str, ...] = ("landing", "signup", "activated", "purchase"),
    cohort_event: str = "activated",
    activity_event: str = "active",
) -> dict[str, object]:
    raw_rows = [dict(row) for row in events]
    clean, rejected, quality = clean_events(raw_rows)
    session_events = attach_sessions(clean)
    sessions = {str(row["session_id"]) for row in session_events}

    funnel = build_funnel(clean, funnel_stages)
    retention = cohort_retention(
        clean, cohort_event=cohort_event, activity_event=activity_event
    )
    acquisition = acquisition_summary(clean, conversion_event=cohort_event)

    return {
        "quality": quality,
        "session_count": len(sessions),
        "funnel": funnel,
        "retention": retention,
        "acquisition": acquisition,
        "clean_events": clean,
        "session_events": session_events,
        "rejected_events": rejected,
        "raw_events": raw_rows,
    }


def _write_csv(path: Path, rows: list[Mapping[str, object]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    keys: list[str] = []
    for row in rows:
        for key in row:
            if key not in keys:
                keys.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=keys, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_pipeline(result: dict[str, object], output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    _write_csv(output / "raw_events.csv", result["raw_events"])
    _write_csv(output / "clean_events.csv", result["clean_events"])
    _write_csv(output / "session_events.csv", result["session_events"])
    _write_csv(output / "funnel.csv", result["funnel"])
    _write_csv(output / "retention.csv", result["retention"])
    _write_csv(output / "acquisition.csv", result["acquisition"])

    rejected_rows = [
        {"reasons": "|".join(item["reasons"]), **item["row"]}
        for item in result["rejected_events"]
    ]
    _write_csv(output / "rejected_events.csv", rejected_rows)

    report = {
        "quality": result["quality"],
        "session_count": result["session_count"],
        "funnel": result["funnel"],
        "retention": result["retention"],
        "acquisition": result["acquisition"],
    }
    (output / "report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
