from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.model_runner import MockGoldModelRunner  # noqa: E402
from _lib.files import REPO_ROOT, write_jsonl  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate mock baseline predictions from gold reviewed samples.")
    parser.add_argument("--requests", type=Path, required=True)
    parser.add_argument("--reviewed-dir", type=Path, default=REPO_ROOT / "data" / "reviewed")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    rows = MockGoldModelRunner(args.reviewed_dir).predict_from_requests_path(args.requests)
    write_jsonl(args.out, rows)
    print(f"Wrote {len(rows)} mock predictions to {args.out}")


if __name__ == "__main__":
    main()
