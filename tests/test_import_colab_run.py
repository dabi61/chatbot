from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from training.import_colab_run import import_colab_run  # noqa: E402
from training.render_training_summary import render_training_summary  # noqa: E402


class ImportColabRunTests(unittest.TestCase):
    def test_import_colab_run_creates_canonical_run_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            summary = {
                "run_name": "sft_v1_demo",
                "execution_target": "google_colab_pro",
                "base_model": "Qwen2.5-3B-Instruct",
                "config_path": "configs/training/sft_v1.yaml",
                "bundle_path": "/drive/bundles/demo.zip",
                "checkpoint_dir": "/drive/checkpoints/sft_v1_demo",
                "report_dir": "/drive/reports",
                "train_metrics": {"train_loss": 1.23, "global_step": 10, "train_runtime": 12.5},
                "eval_metrics": {"eval_loss": 1.11},
                "sample_output_count": 2,
            }
            sample_outputs = [{"sample_id": "sample_0001"}, {"sample_id": "sample_0002"}]
            trainer_log = [{"loss": 1.2}, {"eval_loss": 1.1}]

            summary_path = tmp / "summary.json"
            sample_outputs_path = tmp / "sample_outputs.json"
            trainer_log_path = tmp / "trainer_log_history.json"
            summary_path.write_text(json.dumps(summary), encoding="utf-8")
            sample_outputs_path.write_text(json.dumps(sample_outputs), encoding="utf-8")
            trainer_log_path.write_text(json.dumps(trainer_log), encoding="utf-8")

            run_dir = import_colab_run(
                summary_path=summary_path,
                sample_outputs_path=sample_outputs_path,
                trainer_log_path=trainer_log_path,
                output_root=tmp / "runs" / "training",
            )

            self.assertTrue((run_dir / "summary.json").exists())
            self.assertTrue((run_dir / "sample_outputs.json").exists())
            self.assertTrue((run_dir / "trainer_log_history.json").exists())
            self.assertTrue((run_dir / "manifest.json").exists())
            self.assertTrue((run_dir / "sample_output_eval_summary.json").exists())
            self.assertTrue((run_dir / "sample_output_eval_summary.md").exists())
            self.assertTrue((run_dir / "runtime_eval_results.json").exists())
            self.assertTrue((run_dir / "runtime_eval_summary.json").exists())
            self.assertTrue((run_dir / "runtime_eval_summary.md").exists())
            self.assertTrue((run_dir / "promotion_gate.json").exists())
            self.assertTrue((run_dir / "promotion_gate.md").exists())

            manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual("google_colab_pro", manifest["execution_target"])
            self.assertEqual(2, manifest["sample_output_count_actual"])

            out_path = render_training_summary(run_dir)
            content = out_path.read_text(encoding="utf-8")
            self.assertIn("Training Run Summary: sft_v1_demo", content)
            self.assertIn("train_loss", content)
            self.assertIn("Sample Output Eval", content)
            self.assertIn("Runtime Eval", content)
            self.assertIn("Promotion Gate", content)


if __name__ == "__main__":
    unittest.main()
