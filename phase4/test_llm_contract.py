import unittest
import json
import statistics
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent


class TestLLMContract(unittest.TestCase):

    def setUp(self):
        self.rows = json.loads(
            (BASE / "llm_input.json").read_text()
        )
        self.output = json.loads(
            (BASE / "llm_output.json").read_text()
        )
        self.evidence = self.output["evidence_fields"]

    def test_json_schema(self):
        self.assertEqual(set(self.output), {
            "key_findings", "evidence_fields", "recommended_action"
        })
        self.assertEqual(len(self.output["key_findings"]), 3)
        self.assertIsInstance(self.output["recommended_action"], str)

    def test_source_records(self):
        self.assertEqual(len(self.rows), 10)
        self.assertEqual(self.evidence["record_count"], 10)

    def test_grounding(self):
        self.assertEqual(
            self.evidence["brand_counts"],
            dict(Counter(r["ProductBrand"] for r in self.rows))
        )
        self.assertAlmostEqual(
            self.evidence["average_price_usd"],
            round(statistics.mean(
                float(r["ProductPrice"]) for r in self.rows
            ), 2)
        )
        self.assertAlmostEqual(
            self.evidence["average_satisfaction"],
            statistics.mean(
                float(r["CustomerSatisfaction"]) for r in self.rows
            )
        )
        positives = sum(int(r["PurchaseIntent"]) for r in self.rows)
        self.assertEqual(
            self.evidence["positive_purchase_intent_count"],
            positives
        )
        self.assertAlmostEqual(
            self.evidence["positive_purchase_intent_rate"],
            positives / len(self.rows)
        )

    def test_prompt_rules(self):
        prompt = (BASE / "llm_prompt.txt").read_text()
        self.assertIn("Do not invent reviews", prompt)
        self.assertIn("Do not generalize beyond this sample", prompt)
        self.assertIn("recommended_action", prompt)


if __name__ == "__main__":
    unittest.main()
  
