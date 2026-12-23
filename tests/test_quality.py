import unittest

from journeyiq.quality import audit_events, clean_events


def event(event_id, **changes):
    row = {
        "event_id": event_id,
        "user_id": "u1",
        "event_name": "page_view",
        "event_time": "2026-01-01T10:00:00+00:00",
        "received_at": "2026-01-01T10:00:03+00:00",
        "channel": "organic",
        "device": "mobile",
        "value": "0",
    }
    row.update(changes)
    return row


class QualityTests(unittest.TestCase):
    def test_audit_counts_duplicates_and_missing_fields(self):
        rows = [event("e1"), event("e1"), event("e3", user_id="")]
        report = audit_events(rows)
        self.assertEqual(report["rows"], 3)
        self.assertEqual(report["duplicate_event_ids"], 1)
        self.assertEqual(report["missing_required_fields"], 1)

    def test_cleaner_keeps_first_valid_event_and_quarantines_bad_rows(self):
        rows = [
            event("e1"),
            event("e1", event_name="purchase"),
            event("e3", user_id=""),
            event("e4", event_time="not-a-date"),
        ]
        clean, rejected, report = clean_events(rows)
        self.assertEqual([row["event_id"] for row in clean], ["e1"])
        self.assertEqual(len(rejected), 3)
        self.assertEqual(report["accepted_rows"], 1)


if __name__ == "__main__":
    unittest.main()
