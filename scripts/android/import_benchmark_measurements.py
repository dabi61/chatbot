from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.files import read_json, write_json  # noqa: E402


def _normalize_text(value: object) -> str:
    return str(value or "").strip()


def _parse_optional_bool(value: object) -> bool | None:
    text = _normalize_text(value).lower()
    if not text:
        return None
    if text in {"true", "1", "yes", "y"}:
        return True
    if text in {"false", "0", "no", "n"}:
        return False
    raise ValueError(f"invalid boolean value: {value}")


def _parse_optional_float(value: object) -> float | None:
    text = _normalize_text(value)
    if not text:
        return None
    return float(text)


def _read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def import_benchmark_measurements(results_path: Path, case_sheet_path: Path, device_sheet_path: Path) -> Path:
    results = read_json(results_path)
    devices = results.get("devices", [])
    if not isinstance(devices, list):
        raise ValueError("results payload must contain a devices list")

    device_rows = _read_csv_rows(device_sheet_path)
    case_rows = _read_csv_rows(case_sheet_path)

    devices_by_name: dict[str, dict] = {}
    for device in devices:
        if not isinstance(device, dict):
            continue
        device_name = _normalize_text(device.get("device_name"))
        if device_name:
            devices_by_name[device_name] = device

    for row in device_rows:
        device_name = _normalize_text(row.get("device_name"))
        if device_name not in devices_by_name:
            raise ValueError(f"device not found in benchmark results: {device_name}")
        device = devices_by_name[device_name]
        quantization = _normalize_text(row.get("quantization"))
        if quantization:
            device["quantization"] = quantization
        selected = _parse_optional_bool(row.get("selected_for_gate"))
        if selected is not None:
            device["selected_for_gate"] = selected
        measurement_status = _normalize_text(row.get("measurement_status"))
        if measurement_status:
            device["measurement_status"] = measurement_status
        notes = _normalize_text(row.get("notes"))
        if notes:
            device["notes"] = notes

        aggregate = dict(device.get("aggregate", {}))
        for key in (
            "parse_pass_rate",
            "reply_only_fallback_rate",
            "controlled_error_rate",
            "first_load_time_ms",
            "first_token_latency_ms",
            "end_to_end_latency_ms",
            "peak_ram_mb",
            "temperature_delta_c",
            "battery_delta_percent",
        ):
            aggregate[key] = _parse_optional_float(row.get(key))
        device["aggregate"] = aggregate

    for row in case_rows:
        device_name = _normalize_text(row.get("device_name"))
        category = _normalize_text(row.get("case_category"))
        runtime_mode = _normalize_text(row.get("runtime_mode"))
        if device_name not in devices_by_name:
            raise ValueError(f"device not found in benchmark results: {device_name}")
        device = devices_by_name[device_name]
        cases = device.get("cases", [])
        if not isinstance(cases, list):
            raise ValueError(f"device cases must be a list for {device_name}")
        match = None
        for case in cases:
            if not isinstance(case, dict):
                continue
            if _normalize_text(case.get("category")) == category and _normalize_text(case.get("mode")) == runtime_mode:
                match = case
                break
        if match is None:
            raise ValueError(f"case not found for device={device_name}, category={category}, runtime_mode={runtime_mode}")

        match["parse_pass"] = _parse_optional_bool(row.get("parse_pass"))
        match["reply_only_fallback_used"] = _parse_optional_bool(row.get("reply_only_fallback_used"))
        match["controlled_error"] = _parse_optional_bool(row.get("controlled_error"))
        match["first_token_latency_ms"] = _parse_optional_float(row.get("first_token_latency_ms"))
        match["end_to_end_latency_ms"] = _parse_optional_float(row.get("end_to_end_latency_ms"))
        notes = _normalize_text(row.get("notes"))
        if notes:
            match["notes"] = notes

    write_json(results_path, results)
    return results_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Import flat Android benchmark measurement CSV files into android_benchmark_results.json.")
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--case-sheet", type=Path, required=True)
    parser.add_argument("--device-sheet", type=Path, required=True)
    args = parser.parse_args()

    out_path = import_benchmark_measurements(args.results, args.case_sheet, args.device_sheet)
    print(f"Updated benchmark results: {out_path}")


if __name__ == "__main__":
    main()
