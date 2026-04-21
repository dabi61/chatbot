from __future__ import annotations

import json
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]


class ColabNotebookTests(unittest.TestCase):
    def test_notebook_is_valid_json_and_contains_core_steps(self) -> None:
        notebook_path = REPO_ROOT / "notebooks" / "colab_sft_unsloth_bootstrap.ipynb"
        payload = json.loads(notebook_path.read_text(encoding="utf-8"))
        self.assertEqual(4, payload["nbformat"])
        cells = payload["cells"]
        joined = "\n".join("".join(cell.get("source", [])) for cell in cells)
        self.assertIn("prepare_colab_bundle.py", joined)
        self.assertIn("SFTTrainer", joined)
        self.assertIn("artifact_manifest", joined)
        self.assertIn("valid_final_contract", joined)
        self.assertIn("generated_ids", joined)
        self.assertIn("sample_max_new_tokens", joined)
        self.assertIn("generation_max_new_tokens", joined)


if __name__ == "__main__":
    unittest.main()
