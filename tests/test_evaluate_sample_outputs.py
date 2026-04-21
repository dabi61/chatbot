from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from training.evaluate_sample_outputs import build_sample_output_eval, evaluate_sample_outputs_file  # noqa: E402


class EvaluateSampleOutputsTests(unittest.TestCase):
    def test_build_sample_output_eval_counts_runtime_vs_strict(self) -> None:
        sample_outputs = [
            {
                "sample_id": "sample_0001",
                "valid_json": True,
                "valid_final_contract": False,
                "parsed_output": {
                    "analysis": {
                        "intent": "reply_after_delay",
                        "mood_user": "slightly_anxious",
                        "mood_other": "light_and_receptive",
                        "user_style": "self_conscious_but_friendly",
                        "other_style": "casual_and_easygoing",
                        "signal_summary": "ok",
                        "confidence": 0.7,
                    },
                    "options": [
                        {"reply": "a", "rationale": "r", "scores": {"relevance": 8, "personal_fit": 8, "naturalness": 8, "tone_fit": 8}},
                        {"reply": "b", "rationale": "r", "scores": {"relevance": 8, "personal_fit": 8, "naturalness": 8, "tone_fit": 8}},
                        {"reply": "c", "rationale": "r", "scores": {"relevance": 8, "personal_fit": 8, "naturalness": 8, "tone_fit": 8}},
                    ],
                    "best_option_index": 0,
                },
            }
        ]
        rows, summary = build_sample_output_eval(sample_outputs, REPO_ROOT / "data" / "reviewed")
        self.assertEqual(summary["runtime_valid_count"], 1)
        self.assertEqual(summary["strict_valid_count"], 0)
        self.assertEqual(summary["canonicalized_count"], 1)
        self.assertEqual(rows[0]["runtime_valid"], 1)
        self.assertEqual(rows[0]["strict_valid"], 0)

    def test_evaluate_sample_outputs_file_writes_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            sample_outputs = [
                {
                    "sample_id": "sample_0001",
                    "valid_json": True,
                    "valid_final_contract": True,
                    "parsed_output": {
                        "analysis": {
                            "intent": "reply_after_delay",
                            "mood_user": "slightly_anxious",
                            "mood_other": "light_and_receptive",
                            "user_style": "self_conscious_but_friendly",
                            "other_style": "casual_and_easygoing",
                            "signal_summary": "ok",
                            "confidence": 0.7,
                        },
                        "options": [
                            {"reply": "a", "rationale": "r", "scores": {"relevance": 8, "personal_fit": 8, "naturalness": 8, "tone_fit": 8}, "total_score": 8.0},
                            {"reply": "b", "rationale": "r", "scores": {"relevance": 8, "personal_fit": 8, "naturalness": 8, "tone_fit": 8}, "total_score": 8.0},
                            {"reply": "c", "rationale": "r", "scores": {"relevance": 8, "personal_fit": 8, "naturalness": 8, "tone_fit": 8}, "total_score": 8.0},
                        ],
                        "best_option_index": 0,
                    },
                }
            ]
            sample_outputs_path = tmp / "sample_outputs.json"
            out_json = tmp / "sample_output_eval_summary.json"
            out_md = tmp / "sample_output_eval_summary.md"
            sample_outputs_path.write_text(json.dumps(sample_outputs), encoding="utf-8")

            evaluate_sample_outputs_file(sample_outputs_path, REPO_ROOT / "data" / "reviewed", out_json, out_md)

            self.assertTrue(out_json.exists())
            self.assertTrue(out_md.exists())
            summary = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual(summary["sample_output_count"], 1)


if __name__ == "__main__":
    unittest.main()
