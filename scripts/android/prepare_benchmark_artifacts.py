from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.contracts import validate_reviewed_sample  # noqa: E402
from _lib.files import REPO_ROOT, read_json, write_json, write_jsonl  # noqa: E402


SPLIT_PRIORITY = {"test": 0, "val": 1, "train": 2}


def _load_selected_devices(results_path: Path) -> list[dict]:
    payload = read_json(results_path)
    devices = payload.get("devices", [])
    if not isinstance(devices, list):
        raise ValueError("android benchmark results payload must contain a devices list")
    selected_devices = [device for device in devices if isinstance(device, dict) and device.get("selected_for_gate", True)]
    if not selected_devices:
        raise ValueError("android benchmark results must contain at least one selected device")
    return selected_devices


def _load_benchmark_cases(cases_path: Path) -> tuple[list[str], list[str]]:
    payload = read_json(cases_path)
    categories = payload.get("categories", [])
    modes = payload.get("modes", [])
    if not isinstance(categories, list) or not all(isinstance(item, str) for item in categories):
        raise ValueError("benchmark cases must define categories as a list of strings")
    if not isinstance(modes, list) or not all(isinstance(item, str) for item in modes):
        raise ValueError("benchmark cases must define modes as a list of strings")
    return categories, modes


def _sample_sort_key(sample: dict) -> tuple[int, str]:
    metadata = sample.get("metadata", {})
    split = str(metadata.get("split", "train"))
    sample_id = str(metadata.get("sample_id", ""))
    return SPLIT_PRIORITY.get(split, 99), sample_id


def _load_selected_samples(reviewed_dir: Path, categories: list[str]) -> list[dict]:
    samples_by_category: dict[str, list[dict]] = {category: [] for category in categories}
    for path in sorted(reviewed_dir.glob("sample_*.json")):
        payload = read_json(path)
        errors = validate_reviewed_sample(payload)
        if errors:
            raise ValueError(f"{path}: {'; '.join(errors)}")
        metadata = payload.get("metadata", {})
        if metadata.get("review_status") != "approved":
            continue
        category = metadata.get("case_category")
        if category in samples_by_category:
            samples_by_category[category].append(payload)

    missing = [category for category, items in samples_by_category.items() if not items]
    if missing:
        raise ValueError(f"missing approved reviewed samples for benchmark categories: {', '.join(missing)}")

    selected_samples: list[dict] = []
    for category in categories:
        selected = sorted(samples_by_category[category], key=_sample_sort_key)[0]
        selected_samples.append(selected)
    return selected_samples


def _build_request_records(run_name: str, selected_samples: list[dict], modes: list[str]) -> list[dict]:
    requests: list[dict] = []
    for sample in selected_samples:
        metadata = sample["metadata"]
        for mode in modes:
            requests.append(
                {
                    "benchmark_request_id": f"{metadata['case_category']}__{mode}",
                    "run_name": run_name,
                    "sample_id": metadata["sample_id"],
                    "case_category": metadata["case_category"],
                    "source_split": metadata["split"],
                    "runtime_mode": mode,
                    "input": sample["input"],
                }
            )
    return requests


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def prepare_benchmark_artifacts(
    run_dir: Path,
    reviewed_dir: Path | None = None,
    results_path: Path | None = None,
    cases_path: Path | None = None,
) -> dict[str, Path]:
    reviewed_dir = reviewed_dir or (REPO_ROOT / "data" / "reviewed")
    results_path = results_path or (run_dir / "android_benchmark_results.json")
    cases_path = cases_path or (REPO_ROOT / "configs" / "android" / "benchmark_cases.json")

    if not run_dir.exists():
        raise ValueError(f"run directory does not exist: {run_dir}")
    if not results_path.exists():
        raise ValueError(f"android benchmark results file does not exist: {results_path}")

    categories, modes = _load_benchmark_cases(cases_path)
    selected_samples = _load_selected_samples(reviewed_dir, categories)
    selected_devices = _load_selected_devices(results_path)

    requests_path = run_dir / "android_benchmark_requests.jsonl"
    case_sheet_path = run_dir / "android_benchmark_case_measurements.csv"
    device_sheet_path = run_dir / "android_benchmark_device_measurements.csv"
    manifest_path = run_dir / "android_benchmark_pack_manifest.json"

    request_records = _build_request_records(run_dir.name, selected_samples, modes)
    write_jsonl(requests_path, request_records)

    case_rows: list[dict] = []
    for device in selected_devices:
        for request in request_records:
            case_rows.append(
                {
                    "device_name": device.get("device_name", ""),
                    "quantization": device.get("quantization", ""),
                    "selected_for_gate": str(bool(device.get("selected_for_gate", True))).lower(),
                    "sample_id": request["sample_id"],
                    "case_category": request["case_category"],
                    "runtime_mode": request["runtime_mode"],
                    "benchmark_request_id": request["benchmark_request_id"],
                    "parse_pass": "",
                    "reply_only_fallback_used": "",
                    "controlled_error": "",
                    "first_token_latency_ms": "",
                    "end_to_end_latency_ms": "",
                    "notes": "",
                }
            )
    _write_csv(
        case_sheet_path,
        [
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
        case_rows,
    )

    device_rows = []
    for device in selected_devices:
        aggregate = device.get("aggregate", {})
        device_rows.append(
            {
                "device_name": device.get("device_name", ""),
                "quantization": device.get("quantization", ""),
                "selected_for_gate": str(bool(device.get("selected_for_gate", True))).lower(),
                "measurement_status": device.get("measurement_status", ""),
                "parse_pass_rate": aggregate.get("parse_pass_rate", ""),
                "reply_only_fallback_rate": aggregate.get("reply_only_fallback_rate", ""),
                "controlled_error_rate": aggregate.get("controlled_error_rate", ""),
                "first_load_time_ms": aggregate.get("first_load_time_ms", ""),
                "first_token_latency_ms": aggregate.get("first_token_latency_ms", ""),
                "end_to_end_latency_ms": aggregate.get("end_to_end_latency_ms", ""),
                "peak_ram_mb": aggregate.get("peak_ram_mb", ""),
                "temperature_delta_c": aggregate.get("temperature_delta_c", ""),
                "battery_delta_percent": aggregate.get("battery_delta_percent", ""),
                "notes": device.get("notes", ""),
            }
        )
    _write_csv(
        device_sheet_path,
        [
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
        device_rows,
    )

    write_json(
        manifest_path,
        {
            "run_name": run_dir.name,
            "benchmark_request_count": len(request_records),
            "selected_device_count": len(selected_devices),
            "categories": categories,
            "modes": modes,
            "selected_samples": [
                {
                    "category": sample["metadata"]["case_category"],
                    "sample_id": sample["metadata"]["sample_id"],
                    "split": sample["metadata"]["split"],
                }
                for sample in selected_samples
            ],
            "files": {
                "requests_jsonl": str(requests_path),
                "case_measurements_csv": str(case_sheet_path),
                "device_measurements_csv": str(device_sheet_path),
            },
            "notes": "Fill the CSV sheets from real Android measurements, then copy the values into android_benchmark_results.json or import them with a helper script.",
        },
    )

    return {
        "requests_jsonl": requests_path,
        "case_measurements_csv": case_sheet_path,
        "device_measurements_csv": device_sheet_path,
        "manifest_json": manifest_path,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare Android benchmark requests and flat measurement sheets for a training run.")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--reviewed-dir", type=Path, default=REPO_ROOT / "data" / "reviewed")
    parser.add_argument("--results", type=Path, default=None)
    parser.add_argument("--cases", type=Path, default=None)
    args = parser.parse_args()

    outputs = prepare_benchmark_artifacts(args.run_dir, args.reviewed_dir, args.results, args.cases)
    for label, path in outputs.items():
        print(f"{label}: {path}")


if __name__ == "__main__":
    main()
