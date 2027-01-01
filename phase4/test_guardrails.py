import unittest
from unittest.mock import patch
from guardrails import require_safe

class TestGuardrails(unittest.TestCase):

    @patch("guardrails.analyze_text")
    def test_benign_input(self, analyze):
        analyze.return_value = {
            "decision": "ALLOW",
            "scores": dict.fromkeys(
                ["Hate", "Sexual", "SelfHarm", "Violence"], 0
            )
        }
        self.assertEqual(
            require_safe("Safe input", "INPUT")["decision"],
            "ALLOW"
        )

    @patch("guardrails.analyze_text")
    def test_all_harm_categories(self, analyze):
        for category in ["Hate", "Sexual", "SelfHarm", "Violence"]:
            with self.subTest(category=category):
                analyze.return_value = {
                    "decision": "BLOCK",
                    "scores": {category: 4}
                }
                with self.assertRaises(ValueError):
                    require_safe("Test fixture", "INPUT")

    @patch("guardrails.analyze_text")
    def test_unsafe_output(self, analyze):
        analyze.return_value = {
            "decision": "BLOCK",
            "scores": {"Violence": 4}
        }
        with self.assertRaises(ValueError):
            require_safe("Test fixture", "OUTPUT")

    @patch("guardrails.analyze_text")
    def test_api_failure(self, analyze):
        analyze.side_effect = RuntimeError("API unavailable")
        with self.assertRaises(RuntimeError):
            require_safe("Safe input", "INPUT")

if __name__ == "__main__":
    unittest.main()
