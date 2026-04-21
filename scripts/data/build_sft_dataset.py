from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.contracts import validate_reviewed_sample  # noqa: E402
from _lib.files import REPO_ROOT, read_json, read_text, stable_split, write_jsonl  # noqa: E402


def load_approved_samples(reviewed_dir: Path) -> list[dict]:
    samples: list[dict] = []
    for path in sorted(reviewed_dir.glob("sample_*.json")):
        payload = read_json(path)
        errors = validate_reviewed_sample(payload)
        if errors:
            raise ValueError(f"{path}: {'; '.join(errors)}")
        if payload["metadata"]["review_status"] != "approved":
            continue
        samples.append(payload)
    return samples


def split_for_sample(sample: dict) -> str:
    split = sample["metadata"].get("split")
    if split in {"train", "val", "test"}:
        return split
    return stable_split(sample["metadata"]["sample_id"])


def build_user_payload(sample: dict, extra: dict | None = None) -> str:
    payload = dict(sample["input"])
    if extra:
        payload.update(extra)
    return json.dumps(payload, ensure_ascii=False, indent=2)


def full_task_record(sample: dict, system_prompt: str, split: str) -> dict:
    return {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": build_user_payload(sample)},
            {"role": "assistant", "content": json.dumps(sample["output"], ensure_ascii=False)},
        ],
        "metadata": {"sample_id": sample["metadata"]["sample_id"], "sample_type": "full_task", "split": split},
    }


def analysis_only_record(sample: dict, system_prompt: str, split: str) -> dict:
    return {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": build_user_payload(sample)},
            {"role": "assistant", "content": json.dumps(sample["output"]["analysis"], ensure_ascii=False)},
        ],
        "metadata": {"sample_id": sample["metadata"]["sample_id"], "sample_type": "analysis_only", "split": split},
    }


def generation_only_record(sample: dict, system_prompt: str, split: str) -> dict:
    options = [{"reply": item["reply"], "rationale": item["rationale"]} for item in sample["output"]["options"]]
    return {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": build_user_payload(sample, {"analysis": sample["output"]["analysis"]})},
            {"role": "assistant", "content": json.dumps({"options": options}, ensure_ascii=False)},
        ],
        "metadata": {"sample_id": sample["metadata"]["sample_id"], "sample_type": "generation_only", "split": split},
    }


def ranking_only_record(sample: dict, system_prompt: str, split: str) -> dict:
    base_options = [{"reply": item["reply"], "rationale": item["rationale"]} for item in sample["output"]["options"]]
    ranked_options = []
    for item in sample["output"]["options"]:
        ranked_options.append(
            {
                "reply": item["reply"],
                "rationale": item["rationale"],
                "scores": item["scores"],
                "total_score": item["total_score"],
            }
        )
    assistant = {"options": ranked_options, "best_option_index": sample["output"]["best_option_index"]}
    return {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": build_user_payload(sample, {"options": base_options, "task": "score_and_select_best"})},
            {"role": "assistant", "content": json.dumps(assistant, ensure_ascii=False)},
        ],
        "metadata": {"sample_id": sample["metadata"]["sample_id"], "sample_type": "ranking_only", "split": split},
    }


def build_records(samples: list[dict], system_prompt: str, seed: int, variant: str) -> dict[str, list[dict]]:
    rng = random.Random(seed)
    buckets: dict[str, list[dict]] = {"train": [], "val": [], "test": []}
    grouped: dict[str, list[dict]] = {"train": [], "val": [], "test": []}
    for sample in samples:
        grouped[split_for_sample(sample)].append(sample)

    for split, group in grouped.items():
        for sample in group:
            buckets[split].append(full_task_record(sample, system_prompt, split))
        if variant == "contract_only":
            continue
        if not group:
            continue
        analysis_count = round(len(group) * 0.25)
        generation_count = round(len(group) * 0.25)
        ranking_count = round(len(group) / 6)
        for sample in rng.sample(group, min(analysis_count, len(group))):
            buckets[split].append(analysis_only_record(sample, system_prompt, split))
        for sample in rng.sample(group, min(generation_count, len(group))):
            buckets[split].append(generation_only_record(sample, system_prompt, split))
        for sample in rng.sample(group, min(ranking_count, len(group))):
            buckets[split].append(ranking_only_record(sample, system_prompt, split))
    return buckets


def main() -> None:
    parser = argparse.ArgumentParser(description="Build SFT dataset JSONL files from approved reviewed samples.")
    parser.add_argument("--reviewed-dir", type=Path, default=REPO_ROOT / "data" / "reviewed")
    parser.add_argument("--prompt-file", type=Path, default=REPO_ROOT / "configs" / "prompts" / "baseline_v1.txt")
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "data" / "sft")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--variant", choices=("mixed", "contract_only"), default="mixed")
    args = parser.parse_args()

    samples = load_approved_samples(args.reviewed_dir)
    system_prompt = read_text(args.prompt_file).strip()
    buckets = build_records(samples, system_prompt, args.seed, args.variant)
    for split, rows in buckets.items():
        write_jsonl(args.out_dir / f"{split}.jsonl", rows)
        print(f"Wrote {len(rows)} SFT rows to {args.out_dir / f'{split}.jsonl'}")


if __name__ == "__main__":
    main()
