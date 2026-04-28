from __future__ import annotations

import csv
import json
import sys
import tempfile
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from _lib.files import read_json, read_jsonl  # noqa: E402
from android.import_benchmark_measurements import import_benchmark_measurements  # noqa: E402
from android.prepare_benchmark_artifacts import prepare_benchmark_artifacts  # noqa: E402


class AndroidBenchmarkArtifactsTests(unittest.TestCase):
    def test_prepare_benchmark_artifacts_writes_requests_and_measurement_sheets(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            run_dir = Path(tmpdir)
            baseline_results = read_json(REPO_ROOT / "runs" / "training" / "sft_v1_schema_forced" / "android_benchmark_results.json")
            (run_dir / "android_benchmark_results.json").write_text(json.dumps(baseline_results), encoding="utf-8")

            outputs = prepare_benchmark_artifacts(run_dir)

            requests = read_jsonl(outputs["requests_jsonl"])
            self.assertEqual(10, len(requests))
            self.assertEqual({"pass1_only", "pass1_and_pass2"}, {item["runtime_mode"] for item in requests})
            self.assertEqual(
                {"ambiguous", "reply_after_delay", "dry_low_effort", "light_flirt", "overthinking"},
                {item["case_category"] for item in requests},
            )

            with outputs["case_measurements_csv"].open("r", encoding="utf-8", newline="") as fh:
                case_rows = list(csv.DictReader(fh))
            self.assertEqual(20, len(case_rows))
            self.assertEqual(
                {"Xiaomi Redmi Note 9S", "Samsung Galaxy S21+"},
                {row["device_name"] for row in case_rows},
            )

            with outputs["device_measurements_csv"].open("r", encoding="utf-8", newline="") as fh:
                device_rows = list(csv.DictReader(fh))
            self.assertEqual(2, len(device_rows))

            manifest = read_json(outputs["manifest_json"])
            self.assertEqual(10, manifest["benchmark_request_count"])
            self.assertEqual(2, manifest["selected_device_count"])

    def test_import_benchmark_measurements_updates_results_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            run_dir = Path(tmpdir)
            results_path = run_dir / "android_benchmark_results.json"
            case_sheet_path = run_dir / "android_benchmark_case_measurements.csv"
            device_sheet_path = run_dir / "android_benchmark_device_measurements.csv"

            results_payload = {
                "devices": [
                    {
                        "device_name": "device_a",
                        "selected_for_gate": True,
                        "quantization": "TODO_quantization_variant",
                        "measurement_status": "todo",
                        "aggregate": {},
                        "cases": [
                            {"category": "ambiguous", "mode": "pass1_only"},
                            {"category": "ambiguous", "mode": "pass1_and_pass2"},
                        ],
                    }
                ]
            }
            results_path.write_text(json.dumps(results_payload), encoding="utf-8")

            with device_sheet_path.open("w", encoding="utf-8", newline="") as fh:
                writer = csv.DictWriter(
                    fh,
                    fieldnames=[
                        "device_name",
                        "quantization",
                        "selected_for_gate",
                        "measurement_status",
                        "parse_pass_rate",
                        "reply_only_fallback_rate",
                        "controlled_error_rate",
                        "first_load_time_ms",
                        "first_token_latency_ms",
                        "end_to_end_latency_ms",
                        "peak_ram_mb",
                        "temperature_delta_c",
                        "battery_delta_percent",
                        "notes",
                    ],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "device_name": "device_a",
                        "quantization": "Q4_K_M",
                        "selected_for_gate": "true",
                        "measurement_status": "completed",
                        "parse_pass_rate": "1.0",
                        "reply_only_fallback_rate": "0.0",
                        "controlled_error_rate": "0.0",
                        "first_load_time_ms": "1400",
                        "first_token_latency_ms": "900",
                        "end_to_end_latency_ms": "2600",
                        "peak_ram_mb": "1800",
                        "temperature_delta_c": "4.5",
                        "battery_delta_percent": "2.0",
                        "notes": "device level note",
                    }
                )

            with case_sheet_path.open("w", encoding="utf-8", newline="") as fh:
                writer = csv.DictWriter(
                    fh,
                    fieldnames=[
                        "device_name",
                        "quantization",
                        "selected_for_gate",
                        "sample_id",
                        "case_category",
                        "runtime_mode",
                        "benchmark_request_id",
                        "parse_pass",
                        "reply_only_fallback_used",
                        "controlled_error",
                        "first_token_latency_ms",
                        "end_to_end_latency_ms",
                        "notes",
                    ],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "device_name": "device_a",
                        "case_category": "ambiguous",
                        "runtime_mode": "pass1_only",
                        "parse_pass": "true",
                        "reply_only_fallback_used": "false",
                        "controlled_error": "false",
                        "first_token_latency_ms": "850",
                        "end_to_end_latency_ms": "2500",
                        "notes": "case note 1",
                    }
                )
                writer.writerow(
                    {
                        "device_name": "device_a",
                        "case_category": "ambiguous",
                        "runtime_mode": "pass1_and_pass2",
                        "parse_pass": "true",
                        "reply_only_fallback_used": "false",
                        "controlled_error": "false",
                        "first_token_latency_ms": "920",
                        "end_to_end_latency_ms": "2700",
                        "notes": "case note 2",
                    }
                )

            import_benchmark_measurements(results_path, case_sheet_path, device_sheet_path)
            updated = read_json(results_path)
            device = updated["devices"][0]
            self.assertEqual("Q4_K_M", device["quantization"])
            self.assertEqual("completed", device["measurement_status"])
            self.assertEqual(1.0, device["aggregate"]["parse_pass_rate"])
            self.assertEqual(1400.0, device["aggregate"]["first_load_time_ms"])
            self.assertEqual(True, device["cases"][0]["parse_pass"])
            self.assertEqual(850.0, device["cases"][0]["first_token_latency_ms"])
            self.assertEqual("case note 1", device["cases"][0]["notes"])


if __name__ == "__main__":
    unittest.main()
