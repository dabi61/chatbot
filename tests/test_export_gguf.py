from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from export.export_gguf import build_export_plan, write_export_artifacts  # noqa: E402


class ExportGgufTests(unittest.TestCase):
    def test_build_export_plan_warns_when_colab_checkpoint_is_not_mapped(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            run_dir = tmp / "runs" / "training" / "sft_v1_schema_forced"
            run_dir.mkdir(parents=True)

            (run_dir / "manifest.json").write_text(
                json.dumps(
                    {
                        "run_name": "sft_v1_schema_forced",
                        "base_model": "Qwen/Qwen2.5-3B-Instruct",
                    }
                ),
                encoding="utf-8",
            )
            (run_dir / "artifact_manifest.json").write_text(
                json.dumps(
                    {
                        "run_name": "sft_v1_schema_forced",
                        "checkpoint_dir": "/content/drive/MyDrive/dating-assistant-model/checkpoints/sft_v1_schema_forced",
                    }
                ),
                encoding="utf-8",
            )

            converter_script = tmp / "convert_hf_to_gguf.py"
            converter_script.write_text("# test converter\n", encoding="utf-8")
            output_dir = tmp / "exports"

            plan = build_export_plan(
                checkpoint_dir=None,
                run_dir=run_dir,
                output_dir=output_dir,
                quantizations=["Q4_K_M"],
                converter_script=converter_script,
                quantize_binary=None,
                base_model_override=None,
                local_colab_root=None,
                python_exe=sys.executable,
                merged_hf_dir=None,
                preferred_android_quantization=None,
                promotion_gate_candidate=False,
            )

            self.assertEqual("Qwen/Qwen2.5-3B-Instruct", plan["base_model"])
            self.assertEqual(
                "/content/drive/MyDrive/dating-assistant-model/checkpoints/sft_v1_schema_forced",
                plan["checkpoint_dir_requested"],
            )
            self.assertIsNone(plan["checkpoint_dir_resolved"])
            self.assertEqual("missing", plan["checkpoint_layout"])
            self.assertIn("--local-colab-root", " ".join(plan["warnings"]))

    def test_build_export_plan_maps_colab_checkpoint_to_local_adapter_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            run_dir = tmp / "runs" / "training" / "sft_v1_schema_forced"
            run_dir.mkdir(parents=True)

            (run_dir / "manifest.json").write_text(
                json.dumps(
                    {
                        "run_name": "sft_v1_schema_forced",
                        "base_model": "Qwen/Qwen2.5-3B-Instruct",
                    }
                ),
                encoding="utf-8",
            )
            (run_dir / "artifact_manifest.json").write_text(
                json.dumps(
                    {
                        "run_name": "sft_v1_schema_forced",
                        "checkpoint_dir": "/content/drive/MyDrive/dating-assistant-model/checkpoints/sft_v1_schema_forced",
                    }
                ),
                encoding="utf-8",
            )

            local_colab_root = tmp / "drive"
            adapter_dir = local_colab_root / "dating-assistant-model" / "checkpoints" / "sft_v1_schema_forced"
            adapter_dir.mkdir(parents=True)
            (adapter_dir / "adapter_config.json").write_text("{}", encoding="utf-8")
            (adapter_dir / "adapter_model.safetensors").write_text("stub", encoding="utf-8")

            converter_script = tmp / "convert_hf_to_gguf.py"
            converter_script.write_text("# test converter\n", encoding="utf-8")
            quantize_binary = tmp / "llama-quantize.exe"
            quantize_binary.write_text("stub", encoding="utf-8")
            output_dir = tmp / "exports"

            plan = build_export_plan(
                checkpoint_dir=None,
                run_dir=run_dir,
                output_dir=output_dir,
                quantizations=["Q4_K_M", "Q8_0"],
                converter_script=converter_script,
                quantize_binary=quantize_binary,
                base_model_override=None,
                local_colab_root=local_colab_root,
                python_exe=sys.executable,
                merged_hf_dir=None,
                preferred_android_quantization="Q8_0",
                promotion_gate_candidate=True,
            )

            self.assertEqual("adapter", plan["checkpoint_layout"])
            self.assertEqual(str(adapter_dir), plan["checkpoint_dir_selected"])
            self.assertTrue(plan["execution"]["needs_merge"])
            self.assertTrue(plan["execution"]["can_execute_now"])
            self.assertEqual("Q8_0", plan["android_manifest_payload"]["quantization"])
            self.assertTrue(plan["promotion_gate_candidate"])
            self.assertEqual(2, len(plan["commands"]["quantize"]))
            self.assertEqual(str(quantize_binary), plan["quantize_binary"])

    def test_build_export_plan_uses_adapter_base_model_when_manifest_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            checkpoint_dir = tmp / "adapter_checkpoint"
            checkpoint_dir.mkdir(parents=True)
            (checkpoint_dir / "adapter_config.json").write_text(
                json.dumps({"base_model_name_or_path": "unsloth/qwen2.5-3b-instruct-unsloth-bnb-4bit"}),
                encoding="utf-8",
            )
            (checkpoint_dir / "adapter_model.safetensors").write_text("stub", encoding="utf-8")

            converter_script = tmp / "convert_hf_to_gguf.py"
            converter_script.write_text("# test converter\n", encoding="utf-8")
            output_dir = tmp / "exports"

            plan = build_export_plan(
                checkpoint_dir=checkpoint_dir,
                run_dir=None,
                output_dir=output_dir,
                quantizations=[],
                converter_script=converter_script,
                quantize_binary=None,
                base_model_override=None,
                local_colab_root=None,
                python_exe=sys.executable,
                merged_hf_dir=None,
                preferred_android_quantization=None,
                promotion_gate_candidate=False,
            )

            self.assertEqual("adapter", plan["checkpoint_layout"])
            self.assertEqual(
                "unsloth/qwen2.5-3b-instruct-unsloth-bnb-4bit",
                plan["base_model"],
            )
            self.assertEqual(
                "unsloth/qwen2.5-3b-instruct-unsloth-bnb-4bit",
                plan["adapter_base_model"],
            )

    def test_write_export_artifacts_writes_manifest_and_command_plan(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            output_dir = tmp / "exports"
            output_dir.mkdir(parents=True)

            plan = {
                "run_name": "sft_v1_schema_forced",
                "checkpoint_layout": "missing",
                "warnings": ["Resolved checkpoint directory does not exist locally."],
                "commands": {
                    "convert_to_f16": [
                        sys.executable,
                        str(tmp / "convert_hf_to_gguf.py"),
                        "",
                        "--outfile",
                        str(output_dir / "sft_v1_schema_forced-f16.gguf"),
                        "--outtype",
                        "f16",
                    ],
                    "quantize": [
                        {"quantization": "Q4_K_M", "argv": []},
                    ],
                },
                "android_manifest_payload": {
                    "runName": "sft_v1_schema_forced",
                    "baseModel": "Qwen/Qwen2.5-3B-Instruct",
                    "quantization": "Q4_K_M",
                    "promotionGateCandidate": False,
                },
                "android_manifest_path": str(output_dir / "benchmark_model_manifest.json"),
            }

            manifest_path, commands_path = write_export_artifacts(plan, output_dir)

            self.assertTrue(manifest_path.exists())
            self.assertTrue(commands_path.exists())

            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual("sft_v1_schema_forced", manifest["run_name"])

            commands_text = commands_path.read_text(encoding="utf-8")
            self.assertIn("GGUF export plan for sft_v1_schema_forced", commands_text)
            self.assertIn("Missing llama-quantize binary for Q4_K_M", commands_text)
            self.assertIn("benchmark_model_manifest.json", commands_text)


if __name__ == "__main__":
    unittest.main()
