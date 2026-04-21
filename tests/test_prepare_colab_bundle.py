from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
import unittest
import zipfile


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from training.prepare_colab_bundle import create_bundle  # noqa: E402


class PrepareColabBundleTests(unittest.TestCase):
    def test_create_bundle_writes_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            output = Path(tmpdir) / "bundle.zip"
            create_bundle(output, include_preference=True)
            self.assertTrue(output.exists())
            with zipfile.ZipFile(output, "r") as zf:
                names = set(zf.namelist())
                self.assertIn("bundle_manifest.json", names)
                self.assertIn("configs/schemas/final_output.schema.json", names)
                self.assertIn("configs/training/sft_v1.yaml", names)
                self.assertIn("configs/training/sft_v1_contract_only.yaml", names)
                self.assertIn("configs/training/sft_v1_schema_forced.yaml", names)
                self.assertIn("configs/prompts/baseline_schema_forced_v1.txt", names)
                self.assertIn("data/sft_contract_only/train.jsonl", names)
                self.assertIn("data/sft_schema_forced/train.jsonl", names)
                self.assertIn("notebooks/colab_sft_unsloth_bootstrap.ipynb", names)
                manifest = json.loads(zf.read("bundle_manifest.json").decode("utf-8"))
                self.assertEqual("google_colab_pro", manifest["execution_target"])
                self.assertTrue(manifest["include_preference"])


if __name__ == "__main__":
    unittest.main()
