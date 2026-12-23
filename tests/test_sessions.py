import unittest

from journeyiq.sessions import attach_sessions


class SessionTests(unittest.TestCase):
    def test_inactivity_gap_starts_a_new_session(self):
        rows = [
            {"event_id": "e1", "user_id": "u1", "event_time": "2026-01-01T09:00:00+00:00"},
            {"event_id": "e2", "user_id": "u1", "event_time": "2026-01-01T09:12:00+00:00"},
            {"event_id": "e3", "user_id": "u1", "event_time": "2026-01-01T10:00:00+00:00"},
        ]
        result = attach_sessions(rows, inactivity_minutes=30)
        self.assertEqual([row["session_number"] for row in result], [1, 1, 2])
        self.assertEqual(len({row["session_id"] for row in result}), 2)

    def test_sessions_are_independent_between_users(self):
        rows = [
            {"event_id": "e1", "user_id": "u1", "event_time": "2026-01-01T09:00:00+00:00"},
            {"event_id": "e2", "user_id": "u2", "event_time": "2026-01-01T09:05:00+00:00"},
        ]
        result = attach_sessions(rows)
        self.assertNotEqual(result[0]["session_id"], result[1]["session_id"])


if __name__ == "__main__":
    unittest.main()
