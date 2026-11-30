import json
import os
import unittest
from unittest.mock import patch

import main


class AnxietyOutputTests(unittest.TestCase):
    def setUp(self):
        self.evaluation = {
            "anxiety_score_gad7": 7,
            "depression_score_100": 50,
            "high_risk_detected": False,
            "risk_trigger_quotes": [],
            "status_summary": "",
            "sleep_status": "",
            "stress_status": "",
            "emotional_status": "",
            "self_regulation_advice": "",
        }

    def analyze_response(self, evaluation):
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
            patch.object(main.genai, "Client") as client_class,
        ):
            client = client_class.return_value
            client.models.generate_content.return_value.text = json.dumps(
                evaluation
            )
            return main.analyze_with_gemini("STU_1", [], "")

    def test_analysis_keeps_gad7_score_on_0_to_21_scale(self):
        result = self.analyze_response(self.evaluation)
        self.assertEqual(result["anxiety_score_gad7"], 7)
        self.assertNotIn("anxiety_score_100", result)

    def test_analysis_rejects_out_of_range_gad7_score(self):
        self.evaluation["anxiety_score_gad7"] = 22
        with self.assertRaisesRegex(RuntimeError, "GAD-7 anxiety score"):
            self.analyze_response(self.evaluation)


if __name__ == "__main__":
    unittest.main()
