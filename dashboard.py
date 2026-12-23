"""Optional local dashboard for a completed JourneyIQ run."""

from __future__ import annotations

import json
from pathlib import Path

import streamlit as st


REPORT_PATH = Path("artifacts/report.json")


def main() -> None:
    st.set_page_config(page_title="JourneyIQ", layout="wide")
    st.title("JourneyIQ")
    st.caption("Event quality, ordered conversion and exact-day cohort retention")

    if not REPORT_PATH.exists():
        st.warning("No report found. Run python -m journeyiq.generate first.")
        st.stop()

    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    quality = report["quality"]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Raw events", f"{quality['rows']:,}")
    col2.metric("Accepted", f"{quality['accepted_rows']:,}")
    col3.metric("Quarantined", f"{quality['rejected_rows']:,}")
    col4.metric("Sessions", f"{report['session_count']:,}")

    st.subheader("Instrumentation checks")
    st.json({
        "duplicate event IDs": quality["duplicate_event_ids"],
        "missing required fields": quality["missing_required_fields"],
        "invalid timestamps": quality["invalid_timestamps"],
        "arrivals more than 24h late": quality["late_arrivals_over_24h"],
    })

    st.subheader("Ordered funnel")
    st.dataframe(report["funnel"], use_container_width=True, hide_index=True)
    st.subheader("Cohort retention")
    st.dataframe(report["retention"], use_container_width=True, hide_index=True)
    st.subheader("Acquisition channels")
    st.dataframe(report["acquisition"], use_container_width=True, hide_index=True)

    st.caption(
        "All figures are generated from synthetic events. Exact-day retention "
        "counts activity on the specified cohort-age day only."
    )


if __name__ == "__main__":
    main()
