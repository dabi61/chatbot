from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.files import read_json  # noqa: E402


def build_summary_markdown(summary: dict, manifest: dict) -> str:
    train_metrics = summary.get("train_metrics", {})
    eval_metrics = summary.get("eval_metrics", {})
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
    return "\n".join(lines) + "\n"


def render_training_summary(run_dir: Path, out_path: Path | None = None) -> Path:
    summary = read_json(run_dir / "summary.json")
    manifest = read_json(run_dir / "manifest.json")
    out_path = out_path or (run_dir / "training_run_summary.md")
    out_path.write_text(build_summary_markdown(summary, manifest), encoding="utf-8")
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
