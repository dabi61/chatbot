from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from android.evaluate_benchmark_results import build_benchmark_summary, evaluate_benchmark_results  # noqa: E402
from android.init_benchmark_template import init_benchmark_template  # noqa: E402
from _lib.files import read_json  # noqa: E402


class EvaluateBenchmarkResultsTests(unittest.TestCase):
    def test_init_benchmark_template_writes_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            run_dir = Path(tmpdir)
            out_path = init_benchmark_template(run_dir)
            self.assertTrue(out_path.exists())
            payload = read_json(out_path)
            self.assertIn("devices", payload)

    def test_build_benchmark_summary_passes_when_two_devices_meet_thresholds(self) -> None:
        thresholds = read_json(REPO_ROOT / "configs" / "android" / "benchmark_thresholds.json")
        complete_cases = [
            {
                "category": category,
                "mode": mode,
                "parse_pass": True,
                "reply_only_fallback_used": False,
                "controlled_error": False,
                "first_token_latency_ms": 700,
                "end_to_end_latency_ms": 2500,
            }
            for category in ["ambiguous", "reply_after_delay", "dry_low_effort", "light_flirt", "overthinking"]
            for mode in ["pass1_only", "pass1_and_pass2"]
        ]
        results = {
            "devices": [
                {
                    "device_name": "device_a",
                    "selected_for_gate": True,
                    "quantization": "Q4_A",
                    "aggregate": {
                        "parse_pass_rate": 0.98,
                        "reply_only_fallback_rate": 0.0,
                        "controlled_error_rate": 0.0,
                        "first_load_time_ms": 1200,
                        "first_token_latency_ms": 800,
                        "end_to_end_latency_ms": 2600,
                        "peak_ram_mb": 1800,
                        "temperature_delta_c": 5.0,
                        "battery_delta_percent": 2.0
                    },
                    "cases": complete_cases,
                },
                {
                    "device_name": "device_b",
                    "selected_for_gate": True,
                    "quantization": "Q4_B",
                    "aggregate": {
                        "parse_pass_rate": 0.97,
                        "reply_only_fallback_rate": 0.0,
                        "controlled_error_rate": 0.0,
                        "first_load_time_ms": 1100,
                        "first_token_latency_ms": 700,
                        "end_to_end_latency_ms": 2500,
                        "peak_ram_mb": 1700,
                        "temperature_delta_c": 4.0,
                        "battery_delta_percent": 1.5
                    },
                    "cases": complete_cases,
                }
            ]
        }
        summary = build_benchmark_summary(results, thresholds)
        self.assertEqual("pass", summary["status"])
        self.assertEqual(2, summary["passing_selected_device_count"])

    def test_build_benchmark_summary_fails_when_case_metrics_are_missing(self) -> None:
        thresholds = read_json(REPO_ROOT / "configs" / "android" / "benchmark_thresholds.json")
        results = {
            "devices": [
                {
                    "device_name": "device_a",
                    "selected_for_gate": True,
                    "quantization": "Q4_A",
                    "aggregate": {
                        "parse_pass_rate": 0.98,
                        "reply_only_fallback_rate": 0.0,
                        "controlled_error_rate": 0.0,
                        "first_load_time_ms": 1200,
                        "first_token_latency_ms": 800,
                        "end_to_end_latency_ms": 2600,
                        "peak_ram_mb": 1800,
                        "temperature_delta_c": 5.0,
                        "battery_delta_percent": 2.0
                    },
                    "cases": [{"category": "ambiguous", "mode": "pass1_only"}],
                },
                {
                    "device_name": "device_b",
                    "selected_for_gate": True,
                    "quantization": "Q4_B",
                    "aggregate": {
                        "parse_pass_rate": 0.97,
                        "reply_only_fallback_rate": 0.0,
                        "controlled_error_rate": 0.0,
                        "first_load_time_ms": 1100,
                        "first_token_latency_ms": 700,
                        "end_to_end_latency_ms": 2500,
                        "peak_ram_mb": 1700,
                        "temperature_delta_c": 4.0,
                        "battery_delta_percent": 1.5
                    },
                    "cases": [{"category": "ambiguous", "mode": "pass1_only"}],
                }
            ]
        }
        summary = build_benchmark_summary(results, thresholds)
        self.assertEqual("fail", summary["status"])
        self.assertIn("case_metrics_incomplete", summary["device_results"][0]["fail_checks"])

    def test_evaluate_benchmark_results_writes_summary_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            results_path = tmp / "android_benchmark_results.json"
            results = {"devices": []}
            results_path.write_text(json.dumps(results), encoding="utf-8")
            out_json, out_md = evaluate_benchmark_results(results_path)
            self.assertTrue(out_json.exists())
            self.assertTrue(out_md.exists())
            payload = read_json(out_json)
            self.assertEqual("pending", payload["status"])


if __name__ == "__main__":
    unittest.main()
