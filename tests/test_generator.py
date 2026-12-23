import unittest

from journeyiq.generate import generate_events
from journeyiq.pipeline import run_pipeline


class GeneratorTests(unittest.TestCase):
    def test_seeded_stream_is_reproducible(self):
        kwargs = {
            "users": 30,
            "seed": 11,
            "duplicate_rate": 0.05,
            "missing_field_rate": 0.05,
            "late_arrival_rate": 0.05,
        }
        first = generate_events(**kwargs)
        second = generate_events(**kwargs)
        self.assertEqual(first, second)

    def test_generated_anomalies_reach_the_quality_report(self):
        events = generate_events(
            users=30,
            seed=11,
            duplicate_rate=0.05,
            missing_field_rate=0.05,
            late_arrival_rate=0.05,
        )
        result = run_pipeline(events)
        self.assertGreater(result["quality"]["duplicate_event_ids"], 0)
        self.assertGreater(result["quality"]["missing_required_fields"], 0)
        self.assertGreater(result["quality"]["late_arrivals_over_24h"], 0)
        self.assertGreater(result["quality"]["accepted_rows"], 0)


if __name__ == "__main__":
    unittest.main()
