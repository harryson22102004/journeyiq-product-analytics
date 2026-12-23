import unittest

from journeyiq.llm_eval import evaluate_response


class LLMGroundingEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "evidence": [
                {
                    "id": "protocol-duration",
                    "text": (
                        "The intervention period lasted 8 weeks. "
                        "Participants completed one check-in each week."
                    ),
                },
                {
                    "id": "protocol-sample",
                    "text": "The study enrolled 180 participants.",
                },
            ],
            "claims": [
                {
                    "text": "The intervention period lasted 12 weeks.",
                    "citations": ["protocol-duration"],
                },
                {
                    "text": "Participants completed one check-in each week.",
                    "citations": ["protocol-duration"],
                },
                {
                    "text": "The study enrolled 240 participants.",
                    "citations": ["protocol-sample"],
                },
                {
                    "text": "The intervention increased activity by 30%.",
                    "citations": [],
                },
                {
                    "text": "The intervention period lasted 8 weeks.",
                    "citations": ["missing-source"],
                },
            ],
        }

    def test_detects_conflicting_numeric_claim(self):
        report = evaluate_response(self.payload)
        self.assertEqual(report["results"][0]["verdict"], "conflicting_literal")
        self.assertEqual(
            report["results"][0]["literal_checks"][0]["evidence_values"],
            ["8"],
        )

    def test_accepts_matching_grounded_claim(self):
        report = evaluate_response(self.payload)
        self.assertEqual(report["results"][1]["verdict"], "supported")

    def test_detects_conflicting_sample_size(self):
        report = evaluate_response(self.payload)
        self.assertEqual(report["results"][2]["verdict"], "conflicting_literal")

    def test_flags_uncited_claim(self):
        report = evaluate_response(self.payload)
        self.assertEqual(report["results"][3]["verdict"], "uncited")

    def test_flags_unknown_citation(self):
        report = evaluate_response(self.payload)
        self.assertEqual(report["results"][4]["verdict"], "invalid_citation")
        self.assertEqual(report["results"][4]["unknown_citations"], ["missing-source"])

    def test_report_requires_human_review_when_any_claim_is_flagged(self):
        report = evaluate_response(self.payload)
        self.assertEqual(report["decision"], "human_review_required")
        self.assertEqual(report["metrics"]["claim_count"], 5)
        self.assertEqual(report["metrics"]["supported_claim_count"], 1)
        self.assertEqual(report["metrics"]["flagged_claim_count"], 4)

    def test_rejects_invalid_threshold(self):
        with self.assertRaises(ValueError):
            evaluate_response(self.payload, min_token_coverage=1.1)

    def test_rejects_duplicate_evidence_ids(self):
        payload = {
            "evidence": [
                {"id": "same", "text": "Source one."},
                {"id": "same", "text": "Source two."},
            ],
            "claims": [{"text": "A claim.", "citations": ["same"]}],
        }
        with self.assertRaises(ValueError):
            evaluate_response(payload)


if __name__ == "__main__":
    unittest.main()
