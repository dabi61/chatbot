from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from _lib.baseline_mock import build_mock_predictions, load_gold_outputs  # noqa: E402


class BaselineMockTests(unittest.TestCase):
    def test_load_gold_outputs_contains_seed_sample(self) -> None:
        gold = load_gold_outputs(REPO_ROOT / "data" / "reviewed")
        self.assertIn("sample_0001", gold)
        self.assertIn("analysis", gold["sample_0001"])

    def test_build_mock_predictions_uses_gold_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            requests_path = Path(tmpdir) / "requests.jsonl"
            row = {
                "sample_id": "sample_0001",
                "prompt_version": "baseline_v1.txt",
                "system_prompt": "x",
                "input": {},
            }
            requests_path.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
            rows = build_mock_predictions(requests_path, REPO_ROOT / "data" / "reviewed")
            self.assertEqual(1, len(rows))
            self.assertEqual("sample_0001", rows[0]["sample_id"])
            self.assertEqual("mock_gold", rows[0]["mode"])
            self.assertIn("analysis", rows[0]["output"])


if __name__ == "__main__":
    unittest.main()
