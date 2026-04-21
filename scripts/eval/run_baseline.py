from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.contracts import validate_reviewed_sample  # noqa: E402
from _lib.files import REPO_ROOT, iter_json_files, read_json, read_text, timestamp_run_name, write_json, write_jsonl  # noqa: E402


def load_test_samples(reviewed_dir: Path) -> list[dict]:
    samples: list[dict] = []
    for path in sorted(reviewed_dir.glob("sample_*.json")):
        payload = read_json(path)
        errors = validate_reviewed_sample(payload)
        if errors:
            raise ValueError(f"{path}: {'; '.join(errors)}")
        if payload["metadata"]["review_status"] == "approved" and payload["metadata"]["split"] == "test":
            samples.append(payload)
    return samples


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare a baseline run pack from reviewed test samples.")
    parser.add_argument("--reviewed-dir", type=Path, default=REPO_ROOT / "data" / "reviewed")
    parser.add_argument("--prompt-file", type=Path, default=REPO_ROOT / "configs" / "prompts" / "baseline_v1.txt")
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args()

    run_name = timestamp_run_name("baseline", "v1")
    out_dir = args.out_dir or (REPO_ROOT / "runs" / "baseline" / run_name)
    out_dir.mkdir(parents=True, exist_ok=True)
    prompt_text = read_text(args.prompt_file).strip()
    samples = load_test_samples(args.reviewed_dir)
    requests = [
        {
            "sample_id": sample["metadata"]["sample_id"],
            "prompt_version": args.prompt_file.name,
            "system_prompt": prompt_text,
            "input": sample["input"],
        }
        for sample in samples
    ]
    write_jsonl(out_dir / "requests.jsonl", requests)
    write_json(
        out_dir / "manifest.json",
        {
            "run_name": run_name,
            "prompt_file": str(args.prompt_file.relative_to(REPO_ROOT)),
            "sample_count": len(samples),
            "notes": "This run pack prepares baseline requests. Actual model invocation is not implemented in this repo bootstrap.",
        },
    )
    with (out_dir / "manual_scoring_sheet.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "sample_id",
                "json_valid",
                "analysis_score",
                "naturalness_score",
                "diversity_score",
                "ranking_score",
                "overclaim_flag",
                "notes",
            ],
        )
        writer.writeheader()
        for sample in samples:
            writer.writerow({"sample_id": sample["metadata"]["sample_id"]})
    print(f"Prepared baseline run pack in {out_dir}")


if __name__ == "__main__":
    main()
