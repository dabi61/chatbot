from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.files import REPO_ROOT, iter_json_files, read_json, write_jsonl  # noqa: E402


def build_queue(input_dir: Path, output_path: Path) -> int:
    queue_items = []
    for path in iter_json_files(input_dir):
        try:
            payload = read_json(path)
        except json.JSONDecodeError:
            queue_items.append(
                {
                    "sample_id": path.stem,
                    "source_path": str(path.relative_to(REPO_ROOT)),
                    "review_status": "rejected",
                    "notes": "invalid_json",
                }
            )
            continue
        queue_items.append(
            {
                "sample_id": payload.get("metadata", {}).get("sample_id", path.stem),
                "source_path": str(path.relative_to(REPO_ROOT)),
                "source_type": payload.get("metadata", {}).get("source_type", "unknown"),
                "review_status": "draft",
            }
        )
    write_jsonl(output_path, queue_items)
    return len(queue_items)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build review queue from anonymized samples.")
    parser.add_argument("--input-dir", type=Path, default=REPO_ROOT / "data" / "anonymized")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "data" / "reviewed" / "review_queue.jsonl")
    args = parser.parse_args()
    count = build_queue(args.input_dir, args.out)
    print(f"Wrote {count} review queue items to {args.out}")


if __name__ == "__main__":
    main()
