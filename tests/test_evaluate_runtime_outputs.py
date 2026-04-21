from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from training.evaluate_runtime_outputs import build_runtime_eval, evaluate_runtime_outputs_file  # noqa: E402


class EvaluateRuntimeOutputsTests(unittest.TestCase):
    def test_build_runtime_eval_counts_statuses(self) -> None:
        sample_outputs = [
            {
                "sample_id": "sample_ok",
                "raw_generated_text": json.dumps(
                    {
                        "analysis": {
                            "intent": "reply_after_delay",
                            "mood_user": "neutral",
                            "mood_other": "neutral",
                            "user_style": "casual",
                            "other_style": "casual",
                            "signal_summary": "ok",
                            "confidence": 0.8,
                        },
                        "options": [
                            {"reply": "a", "rationale": "ra", "scores": {"relevance": 9, "personal_fit": 9, "naturalness": 9, "tone_fit": 9}},
                            {"reply": "b", "rationale": "rb", "scores": {"relevance": 8, "personal_fit": 8, "naturalness": 8, "tone_fit": 8}},
                            {"reply": "c", "rationale": "rc", "scores": {"relevance": 7, "personal_fit": 7, "naturalness": 7, "tone_fit": 7}},
                        ],
                        "best_option_index": 0,
                    }
                ),
            },
            {
                "sample_id": "sample_fallback",
                "raw_generated_text": '{"options":[{"reply":"xin chao"',
            },
            {
                "sample_id": "sample_error",
                "raw_generated_text": "not json",
            },
        ]
        runtime_defaults = json.loads((REPO_ROOT / "configs" / "android" / "runtime_defaults.json").read_text(encoding="utf-8"))
        rows, summary = build_runtime_eval(sample_outputs, runtime_defaults)
        self.assertEqual(summary["sample_output_count"], 3)
        self.assertEqual(summary["ok_count"], 1)
        self.assertEqual(summary["reply_only_fallback_count"], 1)
        self.assertEqual(summary["controlled_error_count"], 1)
        self.assertEqual(rows[0]["status"], "ok")
        self.assertEqual(rows[1]["status"], "reply_only_fallback")
        self.assertEqual(rows[2]["status"], "controlled_error")

    def test_evaluate_runtime_outputs_file_writes_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            sample_outputs_path = tmp / "sample_outputs.json"
            sample_outputs_path.write_text(json.dumps([{"sample_id": "sample_error", "raw_generated_text": "not json"}]), encoding="utf-8")
            out_results = tmp / "runtime_eval_results.json"
            out_summary_json = tmp / "runtime_eval_summary.json"
            out_summary_md = tmp / "runtime_eval_summary.md"
            evaluate_runtime_outputs_file(
                sample_outputs_path=sample_outputs_path,
                runtime_defaults_path=REPO_ROOT / "configs" / "android" / "runtime_defaults.json",
                out_results_json=out_results,
                out_summary_json=out_summary_json,
                out_summary_md=out_summary_md,
            )
            self.assertTrue(out_results.exists())
            self.assertTrue(out_summary_json.exists())
            self.assertTrue(out_summary_md.exists())
            summary = json.loads(out_summary_json.read_text(encoding="utf-8"))
            self.assertEqual(summary["sample_output_count"], 1)


if __name__ == "__main__":
    unittest.main()
