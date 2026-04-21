from __future__ import annotations

import sys
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "scripts" / "eval"))

from _lib.files import read_json  # noqa: E402
from score_outputs import build_scoring_artifacts  # noqa: E402


class ScoreOutputsTests(unittest.TestCase):
    def test_build_scoring_artifacts_uses_runtime_canonicalization(self) -> None:
        reviewed_sample = read_json(REPO_ROOT / "data" / "reviewed" / "sample_0001.json")
        output = reviewed_sample["output"]
        prediction = {
            "sample_id": reviewed_sample["metadata"]["sample_id"],
            "output": {
                "analysis": output["analysis"],
                "options": [
                    {
                        "reply": option["reply"],
                        "rationale": option["rationale"],
                        "scores": option["scores"],
                    }
                    for option in output["options"]
                ],
                "best_option_index": output["best_option_index"],
            },
        }
        rows, summary = build_scoring_artifacts([prediction], REPO_ROOT / "data" / "reviewed")
        self.assertEqual(summary["validation_mode"], "runtime")
        self.assertEqual(summary["json_valid_count"], 1)
        self.assertEqual(summary["strict_valid_count"], 0)
        self.assertEqual(summary["canonicalized_count"], 1)
        self.assertEqual(summary["formula_match_count"], 1)
        self.assertEqual(summary["best_reply_match_count"], 1)
        self.assertEqual(rows[0]["json_valid"], 1)
        self.assertEqual(rows[0]["strict_json_valid"], 0)
        self.assertEqual(rows[0]["canonicalized"], 1)
        self.assertIn("canonicalized:", rows[0]["notes"])

    def test_build_scoring_artifacts_does_not_count_formula_for_runtime_invalid_output(self) -> None:
        prediction = {
            "sample_id": "missing_sample",
            "output": {
                "analysis": {
                    "intent": "reply_after_delay",
                    "mood_user": "slightly_anxious",
                    "mood_other": "light_and_receptive",
                    "user_style": "self_conscious_but_friendly",
                    "other_style": "casual_and_easygoing",
                    "signal_summary": "ok",
                    "confidence": 0.7,
                },
                "options": [],
                "best_option_index": 0,
            },
        }
        rows, summary = build_scoring_artifacts([prediction], REPO_ROOT / "data" / "reviewed")
        self.assertEqual(summary["json_valid_count"], 0)
        self.assertEqual(summary["formula_match_count"], 0)
        self.assertEqual(rows[0]["formula_ok"], 0)
        self.assertIn("runtime_errors:", rows[0]["notes"])


if __name__ == "__main__":
    unittest.main()
