import unittest

from journeyiq.metrics import build_funnel, cohort_retention


class MetricsTests(unittest.TestCase):
    def test_funnel_requires_ordered_steps(self):
        rows = [
            {"user_id": "u1", "event_name": "signup", "event_time": "2026-01-01T10:00:00+00:00"},
            {"user_id": "u1", "event_name": "landing", "event_time": "2026-01-01T09:00:00+00:00"},
            {"user_id": "u2", "event_name": "landing", "event_time": "2026-01-01T09:00:00+00:00"},
            {"user_id": "u2", "event_name": "signup", "event_time": "2026-01-01T11:00:00+00:00"},
        ]
        funnel = build_funnel(rows, stages=["landing", "signup"])
        self.assertEqual(funnel[0]["users"], 2)
        self.assertEqual(funnel[1]["users"], 2)
        self.assertAlmostEqual(funnel[1]["conversion_from_previous"], 1.0)

    def test_retention_uses_exact_cohort_age_days(self):
        rows = [
            {"user_id": "u1", "event_name": "activated", "event_time": "2026-01-01T09:00:00+00:00"},
            {"user_id": "u1", "event_name": "active", "event_time": "2026-01-02T09:00:00+00:00"},
            {"user_id": "u2", "event_name": "activated", "event_time": "2026-01-01T09:00:00+00:00"},
            {"user_id": "u2", "event_name": "active", "event_time": "2026-01-08T09:00:00+00:00"},
        ]
        rows_out = cohort_retention(rows, cohort_event="activated", activity_event="active",
                                    horizons=(1, 7))
        day_one = next(row for row in rows_out if row["day"] == 1)
        day_seven = next(row for row in rows_out if row["day"] == 7)
        self.assertEqual(day_one["retained_users"], 1)
        self.assertEqual(day_seven["retained_users"], 1)
        self.assertEqual(day_one["cohort_users"], 2)


if __name__ == "__main__":
    unittest.main()
