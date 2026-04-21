from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.contracts import validate_preference_record, validate_sft_record  # noqa: E402
from _lib.files import REPO_ROOT, read_jsonl  # noqa: E402


def validate_file(path: Path, kind: str) -> list[str]:
    rows = read_jsonl(path)
    errors: list[str] = []
    validator = validate_sft_record if kind == "sft" else validate_preference_record
    for index, row in enumerate(rows):
        row_errors = validator(row)
        if row_errors:
            errors.append(f"{path.name} row {index}: {'; '.join(row_errors)}")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate generated SFT and preference datasets.")
    parser.add_argument("--sft-dir", type=Path, default=REPO_ROOT / "data" / "sft")
    parser.add_argument("--preference-dir", type=Path, default=REPO_ROOT / "data" / "preference")
    args = parser.parse_args()

    all_errors: list[str] = []
    for split in ("train", "val", "test"):
        all_errors.extend(validate_file(args.sft_dir / f"{split}.jsonl", "sft"))
        all_errors.extend(validate_file(args.preference_dir / f"{split}.jsonl", "preference"))
    if all_errors:
        for error in all_errors:
            print(f"ERROR: {error}")
        raise SystemExit(1)
    print("All generated SFT and preference datasets are valid.")


if __name__ == "__main__":
    main()
