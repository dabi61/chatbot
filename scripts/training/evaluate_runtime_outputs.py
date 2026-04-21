from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.files import REPO_ROOT, read_json, write_json  # noqa: E402
from _lib.runtime_processor import load_runtime_defaults, process_runtime_output  # noqa: E402


def _extract_raw_text(row: dict) -> str:
    for key in ("raw_generated_text", "generated_text", "extracted_json_text", "prompt_text"):
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def build_runtime_eval(sample_outputs: list[dict], runtime_defaults: dict) -> tuple[list[dict], dict]:
    rows: list[dict] = []
    status_counts: Counter[str] = Counter()
    stage_counts: Counter[str] = Counter()
    canonicalized_count = 0
    for row in sample_outputs:
        raw_text = _extract_raw_text(row)
        result = process_runtime_output(raw_text=raw_text, runtime_defaults=runtime_defaults)
        status = str(result["status"])
        stage_used = str(result["stage_used"])
        change_count = len(result.get("changes", []))
        if change_count:
            canonicalized_count += 1
        status_counts[status] += 1
        stage_counts[stage_used] += 1
        rows.append(
            {
                "sample_id": row.get("sample_id"),
                "status": status,
                "stage_used": stage_used,
                "change_count": change_count,
                "error_count": len(result.get("errors", [])),
                "trace_length": len(result.get("trace", [])),
                "reformat_attempted": int(bool(result.get("reformat_attempted"))),
                "reformat_used": int(bool(result.get("reformat_used"))),
                "payload_type": "object" if isinstance(result.get("payload"), dict) else type(result.get("payload")).__name__,
                "notes": "; ".join(result.get("changes", []) + result.get("errors", [])),
            }
        )

    total = len(rows)
    summary = {
        "sample_output_count": total,
        "ok_count": status_counts.get("ok", 0),
        "ok_rate": round(status_counts.get("ok", 0) / total, 4) if total else 0.0,
        "reply_only_fallback_count": status_counts.get("reply_only_fallback", 0),
        "reply_only_fallback_rate": round(status_counts.get("reply_only_fallback", 0) / total, 4) if total else 0.0,
        "controlled_error_count": status_counts.get("controlled_error", 0),
        "controlled_error_rate": round(status_counts.get("controlled_error", 0) / total, 4) if total else 0.0,
        "canonicalized_count": canonicalized_count,
        "canonicalized_rate": round(canonicalized_count / total, 4) if total else 0.0,
        "stage_counts": dict(stage_counts),
    }
    return rows, summary


def render_runtime_eval_markdown(summary: dict) -> str:
    lines = [
        "# Runtime Eval",
        "",
        f"- sample_output_count: `{summary.get('sample_output_count', 0)}`",
        f"- ok_count: `{summary.get('ok_count', 0)}`",
        f"- ok_rate: `{summary.get('ok_rate', 0.0)}`",
        f"- reply_only_fallback_count: `{summary.get('reply_only_fallback_count', 0)}`",
        f"- reply_only_fallback_rate: `{summary.get('reply_only_fallback_rate', 0.0)}`",
        f"- controlled_error_count: `{summary.get('controlled_error_count', 0)}`",
        f"- controlled_error_rate: `{summary.get('controlled_error_rate', 0.0)}`",
        f"- canonicalized_count: `{summary.get('canonicalized_count', 0)}`",
        f"- canonicalized_rate: `{summary.get('canonicalized_rate', 0.0)}`",
        "",
        "## Stage Counts",
        "",
    ]
    for stage_name, count in sorted(summary.get("stage_counts", {}).items()):
        lines.append(f"- {stage_name}: `{count}`")
    lines.append("")
    return "\n".join(lines)


def evaluate_runtime_outputs_file(
    sample_outputs_path: Path,
    runtime_defaults_path: Path | None,
    out_results_json: Path,
    out_summary_json: Path,
    out_summary_md: Path,
) -> tuple[Path, Path, Path]:
    sample_outputs = read_json(sample_outputs_path)
    if not isinstance(sample_outputs, list):
        raise ValueError("Sample outputs file must contain a JSON list")
    runtime_defaults = load_runtime_defaults(runtime_defaults_path)
    rows, summary = build_runtime_eval(sample_outputs, runtime_defaults)
    write_json(out_results_json, rows)
    write_json(out_summary_json, summary)
    out_summary_md.write_text(render_runtime_eval_markdown(summary), encoding="utf-8")
    return out_results_json, out_summary_json, out_summary_md


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate sample_outputs.json through the runtime processor.")
    parser.add_argument("--sample-outputs", type=Path, required=True)
    parser.add_argument("--runtime-defaults", type=Path, default=REPO_ROOT / "configs" / "android" / "runtime_defaults.json")
    parser.add_argument("--out-results-json", type=Path, required=True)
    parser.add_argument("--out-summary-json", type=Path, required=True)
    parser.add_argument("--out-summary-md", type=Path, required=True)
    args = parser.parse_args()

    results_path, summary_json_path, summary_md_path = evaluate_runtime_outputs_file(
        sample_outputs_path=args.sample_outputs,
        runtime_defaults_path=args.runtime_defaults,
        out_results_json=args.out_results_json,
        out_summary_json=args.out_summary_json,
        out_summary_md=args.out_summary_md,
    )
    print(f"Wrote runtime eval results to {results_path}")
    print(f"Wrote runtime eval summary to {summary_json_path}")
    print(f"Wrote runtime eval markdown to {summary_md_path}")


if __name__ == "__main__":
    main()
