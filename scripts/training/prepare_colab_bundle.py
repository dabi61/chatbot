from __future__ import annotations

import argparse
import json
from pathlib import Path
import zipfile
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.files import REPO_ROOT, timestamp_run_name  # noqa: E402


def build_file_list(include_preference: bool) -> list[Path]:
    files = [
        REPO_ROOT / "README.md",
        REPO_ROOT / "docs" / "14_MASTER_IMPLEMENTATION_BRIEF.md",
        REPO_ROOT / "docs" / "17_MODEL_TRAINING_AND_EVAL_EXECUTION_PLAN.md",
        REPO_ROOT / "docs" / "20_GOOGLE_COLAB_PRO_TRAINING_SETUP.md",
        REPO_ROOT / "configs" / "schemas" / "final_output.schema.json",
        REPO_ROOT / "configs" / "prompts" / "baseline_v1.txt",
        REPO_ROOT / "configs" / "prompts" / "baseline_schema_forced_v1.txt",
        REPO_ROOT / "configs" / "prompts" / "pass_1_v1.txt",
        REPO_ROOT / "configs" / "prompts" / "pass_2_v1.txt",
        REPO_ROOT / "configs" / "prompts" / "reformat_json_v1.txt",
        REPO_ROOT / "configs" / "training" / "sft_v1.yaml",
        REPO_ROOT / "configs" / "training" / "sft_v1_contract_only.yaml",
        REPO_ROOT / "configs" / "training" / "sft_v1_schema_forced.yaml",
        REPO_ROOT / "configs" / "training" / "sft_v2.yaml",
        REPO_ROOT / "data" / "sft" / "train.jsonl",
        REPO_ROOT / "data" / "sft" / "val.jsonl",
        REPO_ROOT / "data" / "sft" / "test.jsonl",
        REPO_ROOT / "data" / "sft_contract_only" / "train.jsonl",
        REPO_ROOT / "data" / "sft_contract_only" / "val.jsonl",
        REPO_ROOT / "data" / "sft_contract_only" / "test.jsonl",
        REPO_ROOT / "data" / "sft_schema_forced" / "train.jsonl",
        REPO_ROOT / "data" / "sft_schema_forced" / "val.jsonl",
        REPO_ROOT / "data" / "sft_schema_forced" / "test.jsonl",
        REPO_ROOT / "notebooks" / "colab_sft_unsloth_bootstrap.ipynb",
    ]
    if include_preference:
        files.extend(
            [
                REPO_ROOT / "configs" / "training" / "preference_v1.yaml",
                REPO_ROOT / "data" / "preference" / "train.jsonl",
                REPO_ROOT / "data" / "preference" / "val.jsonl",
                REPO_ROOT / "data" / "preference" / "test.jsonl",
            ]
        )
    return files


def create_bundle(output_zip: Path, include_preference: bool) -> None:
    output_zip.parent.mkdir(parents=True, exist_ok=True)
    files = build_file_list(include_preference)
    missing = [str(path) for path in files if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Missing files for Colab bundle: {missing}")

    manifest = {
        "bundle_name": output_zip.name,
        "execution_target": "google_colab_pro",
        "include_preference": include_preference,
        "files": [str(path.relative_to(REPO_ROOT)) for path in files],
    }

    with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in files:
            zf.write(path, arcname=str(path.relative_to(REPO_ROOT)))
        zf.writestr("bundle_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare a Colab training bundle from repo configs and datasets.")
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--include-preference", action="store_true")
    args = parser.parse_args()

    output = args.output or (REPO_ROOT / "exports" / "colab" / f"{timestamp_run_name('colab_bundle', 'v1')}.zip")
    create_bundle(output, args.include_preference)
    print(f"Wrote Colab bundle to {output}")


if __name__ == "__main__":
    main()
