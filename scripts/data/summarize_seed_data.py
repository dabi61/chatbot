from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.contracts import validate_reviewed_sample  # noqa: E402
from _lib.files import REPO_ROOT, iter_json_files, read_json, read_jsonl, write_json  # noqa: E402


def summarize_reviewed(reviewed_dir: Path) -> dict:
    by_split = Counter()
    by_category = Counter()
    by_source = Counter()
    sample_ids = []
    for path in sorted(reviewed_dir.glob("sample_*.json")):
        payload = read_json(path)
        errors = validate_reviewed_sample(payload)
        if errors:
            raise ValueError(f"{path}: {'; '.join(errors)}")
        meta = payload["metadata"]
        if meta["review_status"] != "approved":
            continue
        by_split[meta["split"]] += 1
        by_category[meta["case_category"]] += 1
        by_source[meta["source_type"]] += 1
        sample_ids.append(meta["sample_id"])
    return {
        "approved_sample_count": len(sample_ids),
        "sample_ids": sorted(sample_ids),
        "by_split": dict(sorted(by_split.items())),
        "by_case_category": dict(sorted(by_category.items())),
        "by_source_type": dict(sorted(by_source.items())),
    }


def summarize_jsonl_dataset(path: Path) -> dict:
    rows = read_jsonl(path)
    by_type = Counter()
    for row in rows:
        sample_type = row.get("metadata", {}).get("sample_type", "unknown")
        by_type[sample_type] += 1
    return {"row_count": len(rows), "by_sample_type": dict(sorted(by_type.items()))}


def summarize_preference(path: Path) -> dict:
    rows = read_jsonl(path)
    return {"row_count": len(rows)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Summarize reviewed, SFT and preference seed datasets.")
    parser.add_argument("--reviewed-dir", type=Path, default=REPO_ROOT / "data" / "reviewed")
    parser.add_argument("--sft-dir", type=Path, default=REPO_ROOT / "data" / "sft")
    parser.add_argument("--preference-dir", type=Path, default=REPO_ROOT / "data" / "preference")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "data" / "reviewed" / "seed_dataset_summary.json")
    args = parser.parse_args()

    summary = {
      "reviewed": summarize_reviewed(args.reviewed_dir),
      "sft": {split: summarize_jsonl_dataset(args.sft_dir / f"{split}.jsonl") for split in ("train", "val", "test")},
      "preference": {split: summarize_preference(args.preference_dir / f"{split}.jsonl") for split in ("train", "val", "test")},
    }
    write_json(args.out, summary)
    print(f"Wrote dataset summary to {args.out}")


if __name__ == "__main__":
    main()
