from __future__ import annotations

import sys
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from _lib.contracts import validate_reviewed_sample, validate_sft_record  # noqa: E402
from _lib.files import read_json, read_jsonl  # noqa: E402
from data.build_sft_dataset import build_records, load_approved_samples  # noqa: E402


class BuildSftDatasetTests(unittest.TestCase):
    def test_contract_only_variant_contains_only_full_task_rows(self) -> None:
        reviewed_dir = REPO_ROOT / "data" / "reviewed"
        samples = load_approved_samples(reviewed_dir)
        for sample in samples:
            errors = validate_reviewed_sample(sample)
            self.assertEqual([], errors)
        buckets = build_records(samples, "system prompt", seed=42, variant="contract_only")
        for rows in buckets.values():
            self.assertTrue(rows)
            self.assertTrue(all(row["metadata"]["sample_type"] == "full_task" for row in rows))

    def test_generated_contract_only_rows_are_valid(self) -> None:
        for split in ("train", "val", "test"):
            path = REPO_ROOT / "data" / "sft_contract_only" / f"{split}.jsonl"
            for index, row in enumerate(read_jsonl(path)):
                errors = validate_sft_record(row)
                self.assertEqual([], errors, msg=f"{path} row {index}: {errors}")
                self.assertEqual("full_task", row["metadata"]["sample_type"])


if __name__ == "__main__":
    unittest.main()
