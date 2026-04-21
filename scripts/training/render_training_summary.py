from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.files import read_json  # noqa: E402


def _read_optional_json(path_value: str | None) -> dict:
    if not path_value:
        return {}
    path = Path(path_value)
    if not path.exists() or not path.is_file():
        return {}
    return read_json(path)


def build_summary_markdown(summary: dict, manifest: dict, run_dir: Path | None = None) -> str:
    train_metrics = summary.get("train_metrics", {})
    eval_metrics = summary.get("eval_metrics", {})
    sample_eval = _read_optional_json(manifest["files"].get("sample_output_eval_summary"))
    runtime_eval = _read_optional_json(manifest["files"].get("runtime_eval_summary"))
    promotion_gate = _read_optional_json(manifest["files"].get("promotion_gate"))
    benchmark_eval = _read_optional_json(manifest["files"].get("android_benchmark_summary"))
    if not benchmark_eval and run_dir:
        default_benchmark_summary = run_dir / "android_benchmark_summary.json"
        if default_benchmark_summary.exists():
            benchmark_eval = read_json(default_benchmark_summary)
    lines = [
        f"# Training Run Summary: {summary['run_name']}",
        "",
        "## Run",
        f"- execution_target: `{summary['execution_target']}`",
        f"- base_model: `{summary['base_model']}`",
        f"- config_path: `{summary['config_path']}`",
        f"- checkpoint_dir: `{summary['checkpoint_dir']}`",
        f"- report_dir: `{summary['report_dir']}`",
        f"- sample_output_count: `{summary['sample_output_count']}`",
        "",
        "## Metrics",
        f"- train_loss: `{train_metrics.get('train_loss', 'n/a')}`",
        f"- global_step: `{train_metrics.get('global_step', 'n/a')}`",
        f"- training_runtime: `{train_metrics.get('train_runtime', 'n/a')}`",
        f"- eval_loss: `{eval_metrics.get('eval_loss', 'n/a')}`",
        "",
        "## Import",
        f"- imported_at_utc: `{manifest['imported_at_utc']}`",
        f"- sample_output_count_actual: `{manifest['sample_output_count_actual']}`",
        f"- trainer_log_row_count: `{manifest['trainer_log_row_count']}`",
    ]
    if sample_eval:
        lines.extend(
            [
                "",
                "## Sample Output Eval",
                f"- validation_mode: `{sample_eval.get('validation_mode', 'runtime')}`",
                f"- reported_valid_json_count: `{sample_eval.get('reported_valid_json_count', 0)}`",
                f"- reported_valid_final_contract_count: `{sample_eval.get('reported_valid_final_contract_count', 0)}`",
                f"- runtime_valid_count: `{sample_eval.get('runtime_valid_count', 0)}`",
                f"- strict_valid_count: `{sample_eval.get('strict_valid_count', 0)}`",
                f"- canonicalized_count: `{sample_eval.get('canonicalized_count', 0)}`",
                f"- gold_best_reply_match_count: `{sample_eval.get('gold_best_reply_match_count', 0)}`",
            ]
        )
    if runtime_eval:
        lines.extend(
            [
                "",
                "## Runtime Eval",
                f"- sample_output_count: `{runtime_eval.get('sample_output_count', 0)}`",
                f"- ok_count: `{runtime_eval.get('ok_count', 0)}`",
                f"- ok_rate: `{runtime_eval.get('ok_rate', 0.0)}`",
                f"- reply_only_fallback_count: `{runtime_eval.get('reply_only_fallback_count', 0)}`",
                f"- controlled_error_count: `{runtime_eval.get('controlled_error_count', 0)}`",
                f"- canonicalized_count: `{runtime_eval.get('canonicalized_count', 0)}`",
            ]
        )
    if benchmark_eval:
        lines.extend(
            [
                "",
                "## Android Benchmark",
                f"- status: `{benchmark_eval.get('status', 'pending')}`",
                f"- target_device_count: `{benchmark_eval.get('target_device_count', 0)}`",
                f"- passing_selected_device_count: `{benchmark_eval.get('passing_selected_device_count', 0)}`",
                f"- all_selected_devices_pass: `{benchmark_eval.get('all_selected_devices_pass', False)}`",
            ]
        )
    if promotion_gate:
        lines.extend(
            [
                "",
                "## Promotion Gate",
                f"- status: `{promotion_gate.get('status', 'unknown')}`",
                f"- recommended_next_step: `{promotion_gate.get('recommended_next_step', '')}`",
                f"- benchmark_status: `{promotion_gate.get('benchmark_status', 'pending')}`",
                f"- raw_contract_rate: `{promotion_gate.get('raw_contract_rate', 0.0)}`",
                f"- strict_contract_rate: `{promotion_gate.get('strict_contract_rate', 0.0)}`",
                f"- canonicalized_rate: `{promotion_gate.get('canonicalized_rate', 0.0)}`",
            ]
        )
    return "\n".join(lines) + "\n"


def render_training_summary(run_dir: Path, out_path: Path | None = None) -> Path:
    summary = read_json(run_dir / "summary.json")
    manifest = read_json(run_dir / "manifest.json")
    out_path = out_path or (run_dir / "training_run_summary.md")
    out_path.write_text(build_summary_markdown(summary, manifest, run_dir), encoding="utf-8")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a markdown summary for an imported training run.")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    out_path = render_training_summary(args.run_dir, args.out)
    print(f"Wrote training summary to {out_path}")


if __name__ == "__main__":
    main()
