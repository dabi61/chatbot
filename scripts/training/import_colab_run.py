from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.files import REPO_ROOT, read_json, write_json  # noqa: E402
from training.evaluate_promotion_gate import evaluate_promotion_gate  # noqa: E402
from training.evaluate_runtime_outputs import evaluate_runtime_outputs_file  # noqa: E402
from training.evaluate_sample_outputs import evaluate_sample_outputs_file  # noqa: E402


REQUIRED_SUMMARY_KEYS = {
    "run_name",
    "execution_target",
    "base_model",
    "config_path",
    "checkpoint_dir",
    "report_dir",
    "train_metrics",
    "eval_metrics",
    "sample_output_count",
}


def _copy_file(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)


def import_colab_run(
    summary_path: Path,
    sample_outputs_path: Path,
    trainer_log_path: Path,
    artifact_manifest_path: Path | None = None,
    bundle_manifest_path: Path | None = None,
    output_root: Path | None = None,
) -> Path:
    summary = read_json(summary_path)
    missing = sorted(REQUIRED_SUMMARY_KEYS - set(summary))
    if missing:
        raise ValueError(f"Summary file is missing required keys: {missing}")

    run_name = str(summary["run_name"])
    if summary["execution_target"] != "google_colab_pro":
        raise ValueError("Summary execution_target must be google_colab_pro")

    sample_outputs = read_json(sample_outputs_path)
    trainer_log = read_json(trainer_log_path)

    if not isinstance(sample_outputs, list):
        raise ValueError("Sample outputs file must contain a JSON list")
    if not isinstance(trainer_log, list):
        raise ValueError("Trainer log file must contain a JSON list")

    output_root = output_root or (REPO_ROOT / "runs" / "training")
    run_dir = output_root / run_name
    run_dir.mkdir(parents=True, exist_ok=True)

    summary_dest = run_dir / "summary.json"
    sample_outputs_dest = run_dir / "sample_outputs.json"
    trainer_log_dest = run_dir / "trainer_log_history.json"
    _copy_file(summary_path, summary_dest)
    _copy_file(sample_outputs_path, sample_outputs_dest)
    _copy_file(trainer_log_path, trainer_log_dest)

    imported_files = {
        "summary": str(summary_dest),
        "sample_outputs": str(sample_outputs_dest),
        "trainer_log_history": str(trainer_log_dest),
    }

    sample_eval_json = run_dir / "sample_output_eval_summary.json"
    sample_eval_md = run_dir / "sample_output_eval_summary.md"
    evaluate_sample_outputs_file(
        sample_outputs_path=sample_outputs_dest,
        reviewed_dir=REPO_ROOT / "data" / "reviewed",
        out_json=sample_eval_json,
        out_md=sample_eval_md,
    )
    imported_files["sample_output_eval_summary"] = str(sample_eval_json)
    imported_files["sample_output_eval_markdown"] = str(sample_eval_md)

    runtime_eval_results = run_dir / "runtime_eval_results.json"
    runtime_eval_summary_json = run_dir / "runtime_eval_summary.json"
    runtime_eval_summary_md = run_dir / "runtime_eval_summary.md"
    evaluate_runtime_outputs_file(
        sample_outputs_path=sample_outputs_dest,
        runtime_defaults_path=REPO_ROOT / "configs" / "android" / "runtime_defaults.json",
        out_results_json=runtime_eval_results,
        out_summary_json=runtime_eval_summary_json,
        out_summary_md=runtime_eval_summary_md,
    )
    imported_files["runtime_eval_results"] = str(runtime_eval_results)
    imported_files["runtime_eval_summary"] = str(runtime_eval_summary_json)
    imported_files["runtime_eval_markdown"] = str(runtime_eval_summary_md)

    promotion_gate_json, promotion_gate_md = evaluate_promotion_gate(run_dir)
    imported_files["promotion_gate"] = str(promotion_gate_json)
    imported_files["promotion_gate_markdown"] = str(promotion_gate_md)

    if artifact_manifest_path:
        artifact_dest = run_dir / "artifact_manifest.json"
        _copy_file(artifact_manifest_path, artifact_dest)
        imported_files["artifact_manifest"] = str(artifact_dest)

    if bundle_manifest_path:
        bundle_dest = run_dir / "bundle_manifest.json"
        _copy_file(bundle_manifest_path, bundle_dest)
        imported_files["bundle_manifest"] = str(bundle_dest)

    manifest = {
        "run_name": run_name,
        "stage": "training",
        "execution_target": summary["execution_target"],
        "imported_at_utc": datetime.now(timezone.utc).isoformat(),
        "base_model": summary["base_model"],
        "config_path": summary["config_path"],
        "sample_output_count_expected": summary["sample_output_count"],
        "sample_output_count_actual": len(sample_outputs),
        "trainer_log_row_count": len(trainer_log),
        "files": imported_files,
        "source_paths": {
            "summary": str(summary_path),
            "sample_outputs": str(sample_outputs_path),
            "trainer_log_history": str(trainer_log_path),
            "artifact_manifest": str(artifact_manifest_path) if artifact_manifest_path else None,
            "bundle_manifest": str(bundle_manifest_path) if bundle_manifest_path else None,
        },
    }
    write_json(run_dir / "manifest.json", manifest)
    return run_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="Import a Google Colab training run back into the local repo.")
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--sample-outputs", type=Path, required=True)
    parser.add_argument("--trainer-log", type=Path, required=True)
    parser.add_argument("--artifact-manifest", type=Path, default=None)
    parser.add_argument("--bundle-manifest", type=Path, default=None)
    parser.add_argument("--output-root", type=Path, default=None)
    args = parser.parse_args()

    run_dir = import_colab_run(
        summary_path=args.summary,
        sample_outputs_path=args.sample_outputs,
        trainer_log_path=args.trainer_log,
        artifact_manifest_path=args.artifact_manifest,
        bundle_manifest_path=args.bundle_manifest,
        output_root=args.output_root,
    )
    print(f"Imported Colab run to {run_dir}")


if __name__ == "__main__":
    main()
