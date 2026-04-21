from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from training.evaluate_promotion_gate import build_promotion_gate, evaluate_promotion_gate  # noqa: E402


class EvaluatePromotionGateTests(unittest.TestCase):
    def test_build_promotion_gate_marks_internal_test_ready_when_runtime_is_stable(self) -> None:
        summary = {"sample_output_count": 3}
        sample_eval = {
            "reported_valid_final_contract_count": 1,
            "strict_valid_count": 0,
            "strict_valid_rate": 0.0,
            "canonicalized_count": 3,
        }
        runtime_eval = {
            "ok_count": 3,
            "ok_rate": 1.0,
            "reply_only_fallback_count": 0,
            "reply_only_fallback_rate": 0.0,
            "controlled_error_count": 0,
            "controlled_error_rate": 0.0,
            "canonicalized_count": 3,
            "canonicalized_rate": 1.0,
        }
        gate = build_promotion_gate(summary, sample_eval, runtime_eval, None)
        self.assertEqual("internal_test_ready", gate["status"])
        self.assertIn("runtime_ok_all_samples", gate["pass_checks"])
        self.assertIn("runtime_canonicalization_needed", gate["fail_checks"])

    def test_build_promotion_gate_marks_needs_more_training_when_runtime_has_controlled_error(self) -> None:
        summary = {"sample_output_count": 3}
        sample_eval = {
            "reported_valid_final_contract_count": 0,
            "strict_valid_count": 0,
            "strict_valid_rate": 0.0,
            "canonicalized_count": 0,
        }
        runtime_eval = {
            "ok_count": 2,
            "ok_rate": 0.6667,
            "reply_only_fallback_count": 0,
            "reply_only_fallback_rate": 0.0,
            "controlled_error_count": 1,
            "controlled_error_rate": 0.3333,
            "canonicalized_count": 1,
            "canonicalized_rate": 0.3333,
        }
        gate = build_promotion_gate(summary, sample_eval, runtime_eval, None)
        self.assertEqual("needs_more_training", gate["status"])
        self.assertIn("controlled_error_present", gate["fail_checks"])

    def test_build_promotion_gate_marks_beta_internal_ready_when_benchmark_passes(self) -> None:
        summary = {"sample_output_count": 3}
        sample_eval = {
            "reported_valid_final_contract_count": 1,
            "strict_valid_count": 0,
            "strict_valid_rate": 0.0,
            "canonicalized_count": 3,
        }
        runtime_eval = {
            "ok_count": 3,
            "ok_rate": 1.0,
            "reply_only_fallback_count": 0,
            "reply_only_fallback_rate": 0.0,
            "controlled_error_count": 0,
            "controlled_error_rate": 0.0,
            "canonicalized_count": 3,
            "canonicalized_rate": 1.0,
        }
        benchmark_summary = {"status": "pass"}
        gate = build_promotion_gate(summary, sample_eval, runtime_eval, benchmark_summary)
        self.assertEqual("beta_internal_ready", gate["status"])
        self.assertEqual("pass", gate["benchmark_status"])

    def test_evaluate_promotion_gate_writes_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            run_dir = Path(tmpdir)
            (run_dir / "summary.json").write_text(json.dumps({"sample_output_count": 3}), encoding="utf-8")
            (run_dir / "sample_output_eval_summary.json").write_text(
                json.dumps(
                    {
                        "reported_valid_final_contract_count": 1,
                        "strict_valid_count": 0,
                        "strict_valid_rate": 0.0,
                        "canonicalized_count": 3,
                    }
                ),
                encoding="utf-8",
            )
            (run_dir / "runtime_eval_summary.json").write_text(
                json.dumps(
                    {
                        "ok_count": 3,
                        "ok_rate": 1.0,
                        "reply_only_fallback_count": 0,
                        "reply_only_fallback_rate": 0.0,
                        "controlled_error_count": 0,
                        "controlled_error_rate": 0.0,
                        "canonicalized_count": 3,
                        "canonicalized_rate": 1.0,
                    }
                ),
                encoding="utf-8",
            )
            out_json, out_md = evaluate_promotion_gate(run_dir)
            self.assertTrue(out_json.exists())
            self.assertTrue(out_md.exists())
            payload = json.loads(out_json.read_text(encoding="utf-8"))
            self.assertEqual("internal_test_ready", payload["status"])


if __name__ == "__main__":
    unittest.main()
