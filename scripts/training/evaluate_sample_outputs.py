from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eval"))

from _lib.contracts import validate_final_output, validate_reviewed_sample  # noqa: E402
from _lib.files import REPO_ROOT, read_json, write_json  # noqa: E402
from _lib.schema_contracts import validate_payload_runtime  # noqa: E402


def load_gold(reviewed_dir: Path) -> dict[str, dict]:
    gold: dict[str, dict] = {}
    for path in sorted(reviewed_dir.glob("sample_*.json")):
        payload = read_json(path)
        errors = validate_reviewed_sample(payload)
        if errors:
            raise ValueError(f"{path}: {'; '.join(errors)}")
        if payload["metadata"]["review_status"] == "approved":
            gold[payload["metadata"]["sample_id"]] = payload
    return gold


def _extract_payload(row: dict):
    parsed_output = row.get("parsed_output")
    if isinstance(parsed_output, dict):
        return parsed_output
    extracted = row.get("extracted_json_text")
    if isinstance(extracted, str) and extracted.strip():
        try:
            return json.loads(extracted)
        except json.JSONDecodeError:
            return None
    return None


def build_sample_output_eval(sample_outputs: list[dict], reviewed_dir: Path) -> tuple[list[dict], dict]:
    gold = load_gold(reviewed_dir)
    rows: list[dict] = []
    runtime_valid_count = 0
    strict_valid_count = 0
    canonicalized_count = 0
    gold_best_reply_match_count = 0
    for row in sample_outputs:
        sample_id = row.get("sample_id")
        payload = _extract_payload(row)
        runtime_changes: list[str] = []
        runtime_errors: list[str] = []
        strict_errors: list[str] = []
        canonicalized_payload = None
        if isinstance(payload, dict):
            canonicalized_payload, runtime_changes, runtime_errors = validate_payload_runtime("final", payload)
            strict_errors = validate_final_output(payload)
        else:
            runtime_errors = ["No parsed_output available"]
            strict_errors = ["No parsed_output available"]

        runtime_valid = not runtime_errors
        strict_valid = not strict_errors
        if runtime_valid:
            runtime_valid_count += 1
        if strict_valid:
            strict_valid_count += 1
        if runtime_changes:
            canonicalized_count += 1

        gold_best_reply = None
        predicted_best_reply = None
        if sample_id in gold:
            best_index = gold[sample_id]["output"]["best_option_index"]
            gold_best_reply = gold[sample_id]["output"]["options"][best_index]["reply"]
        if runtime_valid and isinstance(canonicalized_payload, dict):
            predicted_best_reply = canonicalized_payload["options"][canonicalized_payload["best_option_index"]]["reply"]
        best_reply_match = bool(gold_best_reply and predicted_best_reply == gold_best_reply)
        if best_reply_match:
            gold_best_reply_match_count += 1

        note_parts: list[str] = []
        if runtime_changes:
            note_parts.append("canonicalized: " + "; ".join(runtime_changes))
        if runtime_errors:
            note_parts.append("runtime_errors: " + "; ".join(runtime_errors))
        if strict_errors and strict_errors != runtime_errors:
            note_parts.append("strict_only: " + "; ".join(strict_errors))

        rows.append(
            {
                "sample_id": sample_id,
                "reported_valid_json": int(bool(row.get("valid_json"))),
                "reported_valid_final_contract": int(bool(row.get("valid_final_contract"))),
                "runtime_valid": int(runtime_valid),
                "strict_valid": int(strict_valid),
                "canonicalized": int(bool(runtime_changes)),
                "gold_best_reply_match": int(best_reply_match),
                "notes": "; ".join(note_parts),
            }
        )

    total = len(rows)
    summary = {
        "validation_mode": "runtime",
        "sample_output_count": total,
        "reported_valid_json_count": sum(item["reported_valid_json"] for item in rows),
        "reported_valid_final_contract_count": sum(item["reported_valid_final_contract"] for item in rows),
        "runtime_valid_count": runtime_valid_count,
        "runtime_valid_rate": round(runtime_valid_count / total, 4) if total else 0.0,
        "strict_valid_count": strict_valid_count,
        "strict_valid_rate": round(strict_valid_count / total, 4) if total else 0.0,
        "canonicalized_count": canonicalized_count,
        "canonicalized_rate": round(canonicalized_count / total, 4) if total else 0.0,
        "gold_best_reply_match_count": gold_best_reply_match_count,
        "gold_best_reply_match_rate": round(gold_best_reply_match_count / total, 4) if total else 0.0,
    }
    return rows, summary


def render_eval_markdown(summary: dict) -> str:
    lines = [
        "# Sample Output Eval",
        "",
        f"- validation_mode: `{summary.get('validation_mode', 'runtime')}`",
        f"- sample_output_count: `{summary.get('sample_output_count', 0)}`",
        f"- reported_valid_json_count: `{summary.get('reported_valid_json_count', 0)}`",
        f"- reported_valid_final_contract_count: `{summary.get('reported_valid_final_contract_count', 0)}`",
        f"- runtime_valid_count: `{summary.get('runtime_valid_count', 0)}`",
        f"- runtime_valid_rate: `{summary.get('runtime_valid_rate', 0.0)}`",
        f"- strict_valid_count: `{summary.get('strict_valid_count', 0)}`",
        f"- strict_valid_rate: `{summary.get('strict_valid_rate', 0.0)}`",
        f"- canonicalized_count: `{summary.get('canonicalized_count', 0)}`",
        f"- canonicalized_rate: `{summary.get('canonicalized_rate', 0.0)}`",
        f"- gold_best_reply_match_count: `{summary.get('gold_best_reply_match_count', 0)}`",
        f"- gold_best_reply_match_rate: `{summary.get('gold_best_reply_match_rate', 0.0)}`",
        "",
    ]
    return "\n".join(lines)


def evaluate_sample_outputs_file(
    sample_outputs_path: Path,
    reviewed_dir: Path,
    out_json: Path,
    out_md: Path,
) -> tuple[Path, Path]:
    sample_outputs = read_json(sample_outputs_path)
    if not isinstance(sample_outputs, list):
        raise ValueError("Sample outputs file must contain a JSON list")
    _, summary = build_sample_output_eval(sample_outputs, reviewed_dir)
    write_json(out_json, summary)
    out_md.write_text(render_eval_markdown(summary), encoding="utf-8")
    return out_json, out_md


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate training sample_outputs.json using runtime and strict validation.")
    parser.add_argument("--sample-outputs", type=Path, required=True)
    parser.add_argument("--reviewed-dir", type=Path, default=REPO_ROOT / "data" / "reviewed")
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--out-md", type=Path, required=True)
    args = parser.parse_args()

    out_json, out_md = evaluate_sample_outputs_file(
        sample_outputs_path=args.sample_outputs,
        reviewed_dir=args.reviewed_dir,
        out_json=args.out_json,
        out_md=args.out_md,
    )
    print(f"Wrote sample output eval summary to {out_json}")
    print(f"Wrote sample output eval markdown to {out_md}")


if __name__ == "__main__":
    main()
