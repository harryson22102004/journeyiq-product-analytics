# JourneyIQ

**A practical analytics pipeline for the messy part between product events and product decisions.**

A funnel chart is only as trustworthy as the events behind it. Mobile clients retry requests, timestamps arrive late, users move between devices, and an event log is not the same thing as a session or a customer journey.

JourneyIQ starts with those details. It generates a GA4-shaped event stream with a few controlled instrumentation defects, audits and cleans the stream, reconstructs sessions, and calculates ordered funnel and cohort-retention metrics. Every output can be reproduced from a seed.

The current release is deliberately focused on the analytics layer. It does not connect to a live product or collect personal data.

## Run it

Python 3.11 or newer. The core pipeline uses the standard library.

```bash
python -m journeyiq.generate --users 1000 --seed 42 --output artifacts
python -m unittest discover -s tests -v
```

The run writes raw events, accepted events, quarantined rows, sessionised events, funnel steps, retention cohorts and a compact report into `artifacts/`.

Optional extras:

```bash
pip install -e ".[warehouse]"
python -m journeyiq.warehouse --input artifacts/clean_events.csv --database artifacts/journeyiq.duckdb
```

For the optional Streamlit view:

```bash
pip install -e ".[dashboard]"
streamlit run dashboard.py
```

## What is included

- Deterministic event generation with acquisition channel, device and geography attributes.
- Deliberate duplicate IDs, missing required fields and delayed arrivals so that quality checks have something real to catch.
- A quarantine step that keeps rejected rows and their reasons rather than silently dropping them.
- Thirty-minute inactivity sessionisation.
- Ordered, unique-user funnel calculations.
- Cohort retention at exact day offsets (D1, D7 and D30 by default).
- Channel-level activation summaries and DuckDB SQL for further exploration.

## Metric definitions

| Metric | Definition |
|---|---|
| Event quality acceptance | Accepted valid rows divided by all raw rows |
| Funnel users | Distinct users who reached each step after reaching the previous step in the specified order |
| Step conversion | Users at this step divided by users at the previous step |
| D1 / D7 / D30 retention | Cohort users with at least one activity event on exactly that many calendar days after their cohort date |
| Session | A sequence of one user's events separated by no more than 30 minutes of inactivity |

Retention here is an exact-day return metric, not “active at any point during the first seven days.” The distinction matters when comparing results.

## A note on the generated data

The event generator makes synthetic records; its conversion probabilities are design choices, not estimates from a real company. The anomaly rates are also controlled inputs. They are useful for testing the pipeline, but should not be described as industry benchmarks.

The SQL folder contains DuckDB-compatible analytical queries. The Python tests cover core event quality, session, funnel and retention behavior; the DuckDB extra is optional.

## Repository map

```text
journeyiq/
  generate.py    seeded event generator
  quality.py     event audit, validation and quarantine
  sessions.py    inactivity-based session reconstruction
  metrics.py     ordered funnels, retention and channel metrics
  pipeline.py    orchestration and CSV/JSON outputs
  warehouse.py   optional DuckDB loader
sql/
  product_metrics.sql
docs/
  metric-contract.md
tests/
  test_quality.py
  test_sessions.py
  test_metrics.py
  test_pipeline.py
```

## References

The project uses the public GA4 ecommerce export as a reference for event-level analytics and nested event-data workflows: [Google Analytics sample dataset](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset).

The implementation in this repository is original. It is not a copy of a third-party analytics dashboard and does not use private Meta data.
