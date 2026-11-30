import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from Analysis import analysis_tool


class FindLatestLogTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.log_dir = Path(self.temp_dir.name)
        self.log_dir_patch = patch.object(analysis_tool, "LOG_DIR", self.log_dir)
        self.log_dir_patch.start()
        self.addCleanup(self.log_dir_patch.stop)
        self.project_dir_patch = patch.object(
            analysis_tool, "PROJECT_DIR", self.log_dir.parent)
        self.project_dir_patch.start()
        self.addCleanup(self.project_dir_patch.stop)
        self.addCleanup(self.temp_dir.cleanup)

    def write_log(self, filename, subject_id, timestamp):
        path = self.log_dir / filename
        path.write_text(
            json.dumps({"subject_id": subject_id, "timestamp": timestamp}),
            encoding="utf-8",
        )
        return path

    def test_matches_subject_id_with_alternate_separator(self):
        self.write_log(
            "STU-13021_20261127_164456.json",
            "STU-13021",
            "2026-11-27T16:44:56Z",
        )
        self.write_log(
            "STU-13021_20261128_164456.json",
            "STU-13021",
            "2026-11-28T16:44:56Z",
        )

        result = analysis_tool.find_latest_log("STU_13021")

        self.assertEqual(result["subject_id"], "STU-13021")
        self.assertEqual(result["timestamp"], "2026-11-28T16:44:56Z")

    def test_exact_match_takes_precedence_over_separator_alias(self):
        self.write_log(
            "STU-13021_20261129_120000.json",
            "STU-13021",
            "2026-11-29T12:00:00Z",
        )
        self.write_log(
            "STU_13021_20261128_120000.json",
            "STU_13021",
            "2026-11-28T12:00:00Z",
        )

        result = analysis_tool.find_latest_log("STU_13021")

        self.assertEqual(result["subject_id"], "STU_13021")

    def test_ambiguous_separator_aliases_are_rejected(self):
        self.write_log("A-B_C_20261128_120000.json", "A-B_C", "2026-11-28T12:00:00Z")
        self.write_log("A_B-C_20261129_120000.json", "A_B-C", "2026-11-29T12:00:00Z")

        with contextlib.redirect_stdout(io.StringIO()) as output:
            result = analysis_tool.find_latest_log("A_B_C")

        self.assertIsNone(result)
        self.assertIn("ambiguous log IDs", output.getvalue())

    def test_reads_logs_saved_beside_the_distributed_app(self):
        app_log_dir = self.log_dir.parent / "dist" / "logs"
        app_log_dir.mkdir(parents=True)
        path = app_log_dir / "STU_1.json"
        path.write_text(
            json.dumps({"subject_id": "STU_1", "timestamp": "2026-11-30T00:00:00Z"}),
            encoding="utf-8",
        )

        result = analysis_tool.find_latest_log("STU_1")

        self.assertEqual(result["subject_id"], "STU_1")


class AnxietyScoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

    def write_ground_truth(self, contents):
        path = Path(self.temp_dir.name) / "ground_truth.txt"
        path.write_text(contents, encoding="utf-8")
        return path

    def test_gad7_score_stays_on_its_original_scale(self):
        self.assertEqual(analysis_tool.validate_gad7_score(7), 7)
        self.assertEqual(analysis_tool.validate_gad7_score("21"), 21)

    def test_gad7_score_rejects_values_outside_the_0_to_21_range(self):
        for score in (-1, 22, 7.5, True):
            with self.subTest(score=score):
                with self.assertRaises(ValueError):
                    analysis_tool.validate_gad7_score(score)

    def test_ground_truth_accepts_gad7_key_and_legacy_key_as_raw_scores(self):
        common_fields = (
            "Subject_ID: STU_1\n"
            "Ground_Truth_Depression_100: 55\n"
            "High_Risk_Ground_Truth: False\n"
        )
        for key in ("Ground_Truth_Anxiety_GAD7",
                    "Ground_Truth_Anxiety_100"):
            with self.subTest(key=key):
                path = self.write_ground_truth(
                    common_fields + f"{key}: 7\n")
                result = analysis_tool.parse_ground_truth(path)
                self.assertEqual(result["anxiety"], 7)

    def test_ground_truth_rejects_anxiety_above_21(self):
        path = self.write_ground_truth(
            "Subject_ID: STU_1\n"
            "Ground_Truth_Anxiety_GAD7: 22\n"
            "Ground_Truth_Depression_100: 55\n"
            "High_Risk_Ground_Truth: False\n"
        )
        with contextlib.redirect_stdout(io.StringIO()):
            result = analysis_tool.parse_ground_truth(path)
        self.assertIsNone(result)

    def test_gad7_severity_uses_standard_score_bands(self):
        cases = {
            0: "Normal",
            4: "Normal",
            5: "Mild",
            9: "Mild",
            10: "Moderate",
            14: "Moderate",
            15: "Severe",
            21: "Severe",
        }
        for score, expected in cases.items():
            with self.subTest(score=score):
                self.assertEqual(analysis_tool.gad7_severity(score), expected)

    def test_comparison_vectors_normalize_each_score_to_its_own_maximum(self):
        vectors = analysis_tool.comparison_vectors([21, 10.5], [0, 100])
        self.assertEqual(vectors.tolist(), [[1.0, 0.0], [0.5, 1.0]])


if __name__ == "__main__":
    unittest.main()
