import json
import unittest
from unittest.mock import patch

from journeyiq.ollama_demo import generate_claims, run_local_evaluation


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


class OllamaDemoTests(unittest.TestCase):
    def setUp(self):
        self.evidence = [
            {
                "id": "duration",
                "text": "The intervention lasted 8 weeks.",
            }
        ]

    @patch("journeyiq.ollama_demo.urlopen")
    def test_generate_claims_parses_local_chat_response(self, mock_urlopen):
        model_output = {
            "claims": [
                {
                    "text": "The intervention lasted 8 weeks.",
                    "citations": ["duration"],
                }
            ]
        }
        mock_urlopen.return_value = FakeResponse(
            {"message": {"content": json.dumps(model_output)}}
        )

        claims = generate_claims(
            question="How long did the intervention last?",
            evidence=self.evidence,
            model="qwen2.5:3b",
        )

        self.assertEqual(claims, model_output["claims"])
        request = mock_urlopen.call_args.args[0]
        request_body = json.loads(request.data.decode("utf-8"))
        self.assertEqual(request.full_url, "http://localhost:11434/api/chat")
        self.assertEqual(request_body["options"]["temperature"], 0)

    @patch("journeyiq.ollama_demo.urlopen")
    def test_generated_claims_are_passed_to_grounding_evaluator(self, mock_urlopen):
        model_output = {
            "claims": [
                {
                    "text": "The intervention lasted 12 weeks.",
                    "citations": ["duration"],
                }
            ]
        }
        mock_urlopen.return_value = FakeResponse(
            {"message": {"content": json.dumps(model_output)}}
        )

        report = run_local_evaluation(
            {
                "question": "How long did the intervention last?",
                "evidence": self.evidence,
            },
            model="qwen2.5:3b",
        )

        self.assertEqual(
            report["evaluation"]["results"][0]["verdict"],
            "conflicting_literal",
        )
        self.assertEqual(report["evaluation"]["decision"], "human_review_required")

    @patch("journeyiq.ollama_demo.urlopen")
    def test_rejects_malformed_model_output(self, mock_urlopen):
        mock_urlopen.return_value = FakeResponse(
            {"message": {"content": '{"answer":"not claim-level output"}'}}
        )

        with self.assertRaises(ValueError):
            generate_claims(
                question="Question?",
                evidence=self.evidence,
                model="qwen2.5:3b",
            )


if __name__ == "__main__":
    unittest.main()
