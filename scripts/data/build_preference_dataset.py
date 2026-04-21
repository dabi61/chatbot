from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.contracts import validate_reviewed_sample  # noqa: E402
from _lib.files import REPO_ROOT, iter_json_files, read_json, read_text, stable_split, write_jsonl  # noqa: E402


def load_approved_samples(reviewed_dir: Path) -> list[dict]:
    samples: list[dict] = []
    for path in sorted(reviewed_dir.glob("sample_*.json")):
        payload = read_json(path)
        errors = validate_reviewed_sample(payload)
        if errors:
            raise ValueError(f"{path}: {'; '.join(errors)}")
        if payload["metadata"]["review_status"] == "approved":
            samples.append(payload)
    return samples


def split_for_sample(sample: dict) -> str:
    split = sample["metadata"].get("split")
    if split in {"train", "val", "test"}:
        return split
    return stable_split(sample["metadata"]["sample_id"])


def choose_rejected_index(sample: dict) -> int:
    best = sample["output"]["best_option_index"]
    options = sample["output"]["options"]
    candidates = [(idx, item["total_score"]) for idx, item in enumerate(options) if idx != best]
    candidates.sort(key=lambda item: item[1], reverse=True)
    return candidates[0][0]


def build_record(sample: dict, system_prompt: str, split: str) -> dict:
    best = sample["output"]["best_option_index"]
    rejected = choose_rejected_index(sample)
    return {
        "prompt": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(sample["input"], ensure_ascii=False, indent=2)},
        ],
        "chosen": [{"role": "assistant", "content": sample["output"]["options"][best]["reply"]}],
        "rejected": [{"role": "assistant", "content": sample["output"]["options"][rejected]["reply"]}],
        "metadata": {
            "sample_id": sample["metadata"]["sample_id"],
            "split": split,
            "chosen_index": best,
            "rejected_index": rejected,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Build preference dataset JSONL files from approved reviewed samples.")
    parser.add_argument("--reviewed-dir", type=Path, default=REPO_ROOT / "data" / "reviewed")
    parser.add_argument("--prompt-file", type=Path, default=REPO_ROOT / "configs" / "prompts" / "baseline_v1.txt")
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "data" / "preference")
    args = parser.parse_args()

    samples = load_approved_samples(args.reviewed_dir)
    system_prompt = read_text(args.prompt_file).strip()
    buckets: dict[str, list[dict]] = {"train": [], "val": [], "test": []}
    for sample in samples:
        split = split_for_sample(sample)
        buckets[split].append(build_record(sample, system_prompt, split))
    for split, rows in buckets.items():
        write_jsonl(args.out_dir / f"{split}.jsonl", rows)
        print(f"Wrote {len(rows)} preference rows to {args.out_dir / f'{split}.jsonl'}")


if __name__ == "__main__":
    main()
