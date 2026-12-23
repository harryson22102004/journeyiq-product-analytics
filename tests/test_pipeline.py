import unittest

from journeyiq.pipeline import run_pipeline


class PipelineTests(unittest.TestCase):
    def test_pipeline_returns_quality_funnel_and_retention_outputs(self):
        rows = [
            {"event_id": "1", "user_id": "u1", "event_name": "landing", "event_time": "2026-01-01T09:00:00+00:00", "received_at": "2026-01-01T09:00:02+00:00", "channel": "search", "device": "mobile", "value": "0"},
            {"event_id": "2", "user_id": "u1", "event_name": "activated", "event_time": "2026-01-01T09:10:00+00:00", "received_at": "2026-01-01T09:10:02+00:00", "channel": "search", "device": "mobile", "value": "0"},
            {"event_id": "3", "user_id": "u1", "event_name": "active", "event_time": "2026-01-02T09:00:00+00:00", "received_at": "2026-01-02T09:00:02+00:00", "channel": "search", "device": "mobile", "value": "0"},
        ]
        result = run_pipeline(rows)
        self.assertEqual(result["quality"]["accepted_rows"], 3)
        self.assertEqual(result["funnel"][0]["users"], 1)
        self.assertEqual(result["retention"][0]["retained_users"], 1)


if __name__ == "__main__":
    unittest.main()
