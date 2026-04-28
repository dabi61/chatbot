from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.files import REPO_ROOT, read_json, write_json  # noqa: E402


def _load_cases() -> tuple[set[tuple[str, str]], list[str], list[str]]:
    benchmark_cases = read_json(REPO_ROOT / "configs" / "android" / "benchmark_cases.json")
    categories = list(benchmark_cases.get("categories", []))
    modes = list(benchmark_cases.get("modes", []))
    expected_pairs = {(category, mode) for category in categories for mode in modes}
    return expected_pairs, categories, modes


def _is_placeholder_text(value: object) -> bool:
    text = str(value or "").strip().lower()
    if not text:
        return True
    return "todo" in text or "placeholder" in text or text.startswith("target_device_")


def _case_metrics_complete(case: dict) -> bool:
    required_bool_keys = ("parse_pass", "reply_only_fallback_used", "controlled_error")
    required_numeric_keys = ("first_token_latency_ms", "end_to_end_latency_ms")
    for key in required_bool_keys:
        if not isinstance(case.get(key), bool):
            return False
    for key in required_numeric_keys:
        if not isinstance(case.get(key), (int, float)):
            return False
    return True


def _device_gate_checks(device: dict, thresholds: dict, expected_pairs: set[tuple[str, str]]) -> tuple[list[str], list[str]]:
    aggregate = device.get("aggregate", {})
    cases = device.get("cases", [])
    seen_pairs: set[tuple[str, str]] = set()
    duplicate_pairs: set[tuple[str, str]] = set()
    incomplete_case_metrics = False
    unexpected_pairs = False
    for case in cases:
        if not isinstance(case, dict):
            continue
        pair = (str(case.get("category")), str(case.get("mode")))
        if pair in seen_pairs:
            duplicate_pairs.add(pair)
        seen_pairs.add(pair)
        if pair not in expected_pairs:
            unexpected_pairs = True
            continue
        if not _case_metrics_complete(case):
            incomplete_case_metrics = True

    pass_checks: list[str] = []
    fail_checks: list[str] = []

    if _is_placeholder_text(device.get("device_name")):
        fail_checks.append("device_name_missing_or_placeholder")
    else:
        pass_checks.append("device_name_set")

    if _is_placeholder_text(device.get("quantization")):
        fail_checks.append("quantization_missing_or_placeholder")
    else:
        pass_checks.append("quantization_set")

    if seen_pairs == expected_pairs and not duplicate_pairs and not unexpected_pairs:
        pass_checks.append("case_coverage_ok")
    else:
        fail_checks.append("case_coverage_incomplete")

    if incomplete_case_metrics:
        fail_checks.append("case_metrics_incomplete")
    else:
        pass_checks.append("case_metrics_complete")

    checks = [
        ("parse_pass_rate", ">=", thresholds["min_parse_pass_rate"]),
        ("reply_only_fallback_rate", "<=", thresholds["max_reply_only_fallback_rate"]),
        ("controlled_error_rate", "<=", thresholds["max_controlled_error_rate"]),
        ("end_to_end_latency_ms", "<=", thresholds["max_end_to_end_latency_ms"]),
        ("temperature_delta_c", "<=", thresholds["max_temperature_delta_c"]),
        ("battery_delta_percent", "<=", thresholds["max_battery_delta_percent"]),
    ]
    for key, op, target in checks:
        value = aggregate.get(key)
        if not isinstance(value, (int, float)):
            fail_checks.append(f"{key}_missing")
            continue
        if op == ">=" and value >= target:
            pass_checks.append(f"{key}_ok")
        elif op == "<=" and value <= target:
            pass_checks.append(f"{key}_ok")
        else:
            fail_checks.append(f"{key}_out_of_range")

    return pass_checks, fail_checks


def build_benchmark_summary(results: dict, thresholds: dict) -> dict:
    expected_pairs, _, _ = _load_cases()
    devices = results.get("devices", [])
    if not isinstance(devices, list):
        raise ValueError("devices must be a list")

    device_results: list[dict] = []
    selected_devices = [device for device in devices if isinstance(device, dict) and device.get("selected_for_gate", True)]
    passing_selected = 0
    for device in selected_devices:
        pass_checks, fail_checks = _device_gate_checks(device, thresholds, expected_pairs)
        passed = not fail_checks
        if passed:
            passing_selected += 1
        device_results.append(
            {
                "device_name": device.get("device_name", "unknown_device"),
                "selected_for_gate": bool(device.get("selected_for_gate", True)),
                "quantization": device.get("quantization"),
                "passed": passed,
                "pass_checks": pass_checks,
                "fail_checks": fail_checks,
            }
        )

    target_device_count = len(selected_devices)
    enough_devices = target_device_count >= int(thresholds.get("min_target_devices", 2))
    all_selected_pass = target_device_count > 0 and passing_selected == target_device_count

    if target_device_count == 0:
        status = "pending"
    elif enough_devices and all_selected_pass:
        status = "pass"
    else:
        status = "fail"

    summary = {
        "status": status,
        "threshold_profile": thresholds.get("threshold_profile", "default_v1"),
        "target_device_count": target_device_count,
        "min_target_devices": thresholds.get("min_target_devices", 2),
        "passing_selected_device_count": passing_selected,
        "all_selected_devices_pass": all_selected_pass,
        "device_results": device_results,
    }
    return summary


def render_benchmark_markdown(summary: dict) -> str:
    lines = [
        "# Android Benchmark Summary",
        "",
        f"- status: `{summary.get('status', 'pending')}`",
        f"- target_device_count: `{summary.get('target_device_count', 0)}`",
        f"- min_target_devices: `{summary.get('min_target_devices', 0)}`",
        f"- passing_selected_device_count: `{summary.get('passing_selected_device_count', 0)}`",
        f"- all_selected_devices_pass: `{summary.get('all_selected_devices_pass', False)}`",
        "",
        "## Devices",
        "",
    ]
    for device in summary.get("device_results", []):
        lines.append(f"- {device.get('device_name', 'unknown')}: passed=`{device.get('passed', False)}` quantization=`{device.get('quantization', 'n/a')}`")
    lines.append("")
    return "\n".join(lines)


def evaluate_benchmark_results(
    results_path: Path,
    thresholds_path: Path | None = None,
    out_json: Path | None = None,
    out_md: Path | None = None,
) -> tuple[Path, Path]:
    results = read_json(results_path)
    thresholds = read_json(thresholds_path or (REPO_ROOT / "configs" / "android" / "benchmark_thresholds.json"))
    summary = build_benchmark_summary(results, thresholds)
    out_json = out_json or results_path.with_name("android_benchmark_summary.json")
    out_md = out_md or results_path.with_name("android_benchmark_summary.md")
    write_json(out_json, summary)
    out_md.write_text(render_benchmark_markdown(summary), encoding="utf-8")
    return out_json, out_md


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Android benchmark results against default thresholds.")
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--thresholds", type=Path, default=None)
    parser.add_argument("--out-json", type=Path, default=None)
    parser.add_argument("--out-md", type=Path, default=None)
    args = parser.parse_args()

    out_json, out_md = evaluate_benchmark_results(args.results, args.thresholds, args.out_json, args.out_md)
    print(f"Wrote benchmark summary to {out_json}")
    print(f"Wrote benchmark markdown to {out_md}")


if __name__ == "__main__":
    main()
