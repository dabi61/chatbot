from __future__ import annotations

import sys
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from _lib.contracts import validate_preference_record, validate_reviewed_sample, validate_sft_record  # noqa: E402
from _lib.files import iter_json_files, read_json, read_jsonl  # noqa: E402


class SeedDataTests(unittest.TestCase):
    def test_reviewed_samples_are_valid(self) -> None:
        reviewed_dir = REPO_ROOT / "data" / "reviewed"
        for path in sorted(reviewed_dir.glob("sample_*.json")):
            errors = validate_reviewed_sample(read_json(path))
            self.assertEqual([], errors, msg=f"{path}: {errors}")

    def test_generated_sft_rows_are_valid(self) -> None:
        for split in ("train", "val", "test"):
            path = REPO_ROOT / "data" / "sft" / f"{split}.jsonl"
            for index, row in enumerate(read_jsonl(path)):
                errors = validate_sft_record(row)
                self.assertEqual([], errors, msg=f"{path} row {index}: {errors}")

    def test_generated_preference_rows_are_valid(self) -> None:
        for split in ("train", "val", "test"):
            path = REPO_ROOT / "data" / "preference" / f"{split}.jsonl"
            for index, row in enumerate(read_jsonl(path)):
                errors = validate_preference_record(row)
                self.assertEqual([], errors, msg=f"{path} row {index}: {errors}")


if __name__ == "__main__":
    unittest.main()
