from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.files import read_json, write_json  # noqa: E402


def build_promotion_gate(summary: dict, sample_eval: dict, runtime_eval: dict, benchmark_summary: dict | None = None) -> dict:
    sample_count = int(summary.get("sample_output_count", 0) or 0)
    runtime_ok_all = runtime_eval.get("ok_count", 0) == sample_count and sample_count > 0
    no_fallbacks = runtime_eval.get("reply_only_fallback_count", 0) == 0
    no_controlled_errors = runtime_eval.get("controlled_error_count", 0) == 0
    raw_contract_clean = sample_eval.get("reported_valid_final_contract_count", 0) == sample_count and sample_count > 0
    strict_clean = sample_eval.get("strict_valid_count", 0) == sample_count and sample_count > 0
    needs_canonicalization = runtime_eval.get("canonicalized_count", 0) > 0 or sample_eval.get("canonicalized_count", 0) > 0

    pass_checks: list[str] = []
    fail_checks: list[str] = []

    if runtime_ok_all:
        pass_checks.append("runtime_ok_all_samples")
    else:
        fail_checks.append("runtime_not_ok_for_all_samples")

    if no_fallbacks:
        pass_checks.append("no_reply_only_fallback")
    else:
        fail_checks.append("reply_only_fallback_present")

    if no_controlled_errors:
        pass_checks.append("no_controlled_error")
    else:
        fail_checks.append("controlled_error_present")

    if raw_contract_clean:
        pass_checks.append("raw_contract_clean")
    else:
        fail_checks.append("raw_contract_not_clean")

    if strict_clean:
        pass_checks.append("strict_contract_clean")
    else:
        fail_checks.append("strict_contract_not_clean")

    if not needs_canonicalization:
        pass_checks.append("no_runtime_canonicalization_needed")
    else:
        fail_checks.append("runtime_canonicalization_needed")

    if runtime_ok_all and no_fallbacks and no_controlled_errors:
        if raw_contract_clean and strict_clean and not needs_canonicalization:
            status = "preference_gate_candidate"
            recommended_next_step = "Run broader human eval and, if ranking remains the bottleneck, prepare preference training."
        else:
            status = "internal_test_ready"
            recommended_next_step = "Use this checkpoint for internal testing behind the runtime canonicalizer and collect error logs."
    else:
        status = "needs_more_training"
        recommended_next_step = "Iterate on training prompt/data until runtime outputs are stable without fallback or controlled error."

    benchmark_status = "pending"
    if benchmark_summary:
        benchmark_status = str(benchmark_summary.get("status", "fail"))

    if benchmark_status == "pass" and status == "internal_test_ready":
        status = "beta_internal_ready"
        recommended_next_step = "Proceed with internal beta on the benchmarked device set and continue collecting runtime logs."

    if benchmark_status == "pending":
        fail_checks.append("android_benchmark_missing")
    elif benchmark_status == "fail":
        fail_checks.append("android_benchmark_failed")
    elif benchmark_status == "pass":
        pass_checks.append("android_benchmark_passed")

    return {
        "status": status,
        "recommended_next_step": recommended_next_step,
        "benchmark_status": benchmark_status,
        "sample_output_count": sample_count,
        "runtime_ok_rate": runtime_eval.get("ok_rate", 0.0),
        "reply_only_fallback_rate": runtime_eval.get("reply_only_fallback_rate", 0.0),
        "controlled_error_rate": runtime_eval.get("controlled_error_rate", 0.0),
        "raw_contract_rate": round(sample_eval.get("reported_valid_final_contract_count", 0) / sample_count, 4) if sample_count else 0.0,
        "strict_contract_rate": sample_eval.get("strict_valid_rate", 0.0),
        "canonicalized_rate": runtime_eval.get("canonicalized_rate", sample_eval.get("canonicalized_rate", 0.0)),
        "pass_checks": pass_checks,
        "fail_checks": fail_checks,
    }


def render_promotion_gate_markdown(gate: dict) -> str:
    lines = [
        "# Promotion Gate",
        "",
        f"- status: `{gate.get('status', 'unknown')}`",
        f"- recommended_next_step: `{gate.get('recommended_next_step', '')}`",
        f"- benchmark_status: `{gate.get('benchmark_status', 'pending')}`",
        f"- runtime_ok_rate: `{gate.get('runtime_ok_rate', 0.0)}`",
        f"- reply_only_fallback_rate: `{gate.get('reply_only_fallback_rate', 0.0)}`",
        f"- controlled_error_rate: `{gate.get('controlled_error_rate', 0.0)}`",
        f"- raw_contract_rate: `{gate.get('raw_contract_rate', 0.0)}`",
        f"- strict_contract_rate: `{gate.get('strict_contract_rate', 0.0)}`",
        f"- canonicalized_rate: `{gate.get('canonicalized_rate', 0.0)}`",
        "",
        "## Pass Checks",
        "",
    ]
    for item in gate.get("pass_checks", []):
        lines.append(f"- {item}")
    lines.extend(["", "## Fail Checks", ""])
    for item in gate.get("fail_checks", []):
        lines.append(f"- {item}")
    lines.append("")
    return "\n".join(lines)


def evaluate_promotion_gate(run_dir: Path, out_json: Path | None = None, out_md: Path | None = None) -> tuple[Path, Path]:
    summary = read_json(run_dir / "summary.json")
    sample_eval = read_json(run_dir / "sample_output_eval_summary.json")
    runtime_eval = read_json(run_dir / "runtime_eval_summary.json")
    benchmark_summary_path = run_dir / "android_benchmark_summary.json"
    benchmark_summary = read_json(benchmark_summary_path) if benchmark_summary_path.exists() else None
    gate = build_promotion_gate(summary, sample_eval, runtime_eval, benchmark_summary)
    out_json = out_json or (run_dir / "promotion_gate.json")
    out_md = out_md or (run_dir / "promotion_gate.md")
    write_json(out_json, gate)
    out_md.write_text(render_promotion_gate_markdown(gate), encoding="utf-8")
    return out_json, out_md


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate training run promotion gate.")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--out-json", type=Path, default=None)
    parser.add_argument("--out-md", type=Path, default=None)
    args = parser.parse_args()

    out_json, out_md = evaluate_promotion_gate(args.run_dir, args.out_json, args.out_md)
    print(f"Wrote promotion gate JSON to {out_json}")
    print(f"Wrote promotion gate markdown to {out_md}")


if __name__ == "__main__":
    main()
