# Metric contract

A metric name is only useful when its grain, time window and inclusion rules are written down. The definitions below are the contract used in the first release.

| Output | Grain | Rule |
|---|---|---|
| Raw event count | Event | Every row received by the pipeline |
| Accepted event count | Event | Required fields present, timestamps parse, first valid occurrence of each event ID |
| Duplicate event IDs | Event | Repeated occurrences after the first non-empty ID |
| Late arrival | Event | `received_at - event_time > 24 hours`; reported, not automatically rejected |
| Session | User-session | New session after more than 30 minutes without an event |
| Funnel step | User | User reaches the event after the previous funnel step |
| Funnel conversion | Step | Current step's unique users divided by previous step's unique users |
| Cohort | User | Date of the user's first selected cohort event |
| Exact-day retention | User-cohort-day | At least one activity event on the exact calendar date at cohort date plus N days |

## Important distinctions

- A duplicate event ID is not the same as two legitimate events with the same event name.
- A late-arriving event is not necessarily a bad event. It remains in the clean table and is visible in the quality report.
- Sessionisation uses event time, not ingestion time.
- Funnel steps are ordered. A signup event timestamped before the user's landing event does not count as a valid signup step in that journey.
- D7 means activity on the seventh calendar day after the cohort date. It does not mean activity at any time between day 1 and day 7.

The synthetic data generator is designed to exercise these rules. Its generated rates should not be treated as expected product performance.
