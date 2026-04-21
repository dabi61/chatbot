from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.contracts import compute_total_score, validate_final_output, validate_reviewed_sample  # noqa: E402
from _lib.files import REPO_ROOT, read_json, read_jsonl, write_json  # noqa: E402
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


def build_scoring_artifacts(predictions: list[dict], reviewed_dir: Path) -> tuple[list[dict], dict]:
    gold = load_gold(reviewed_dir)
    rows = []
    valid_count = 0
    strict_valid_count = 0
    canonicalized_count = 0
    formula_match_count = 0
    best_reply_match_count = 0
    for item in predictions:
        sample_id = item.get("sample_id")
        output = item.get("output", item)
        runtime_output, runtime_changes, runtime_errors = validate_payload_runtime("final", output)
        strict_errors = validate_final_output(output)
        json_valid = not runtime_errors
        strict_json_valid = not strict_errors
        if json_valid:
            valid_count += 1
        if strict_json_valid:
            strict_valid_count += 1
        if runtime_changes:
            canonicalized_count += 1
        formula_ok = False
        if json_valid:
            formula_ok = True
            for option in runtime_output["options"]:
                if compute_total_score(option["scores"]) != round(float(option["total_score"]), 2):
                    formula_ok = False
                    break
        if formula_ok:
            formula_match_count += 1
        gold_best_reply = None
        if sample_id in gold:
            best_index = gold[sample_id]["output"]["best_option_index"]
            gold_best_reply = gold[sample_id]["output"]["options"][best_index]["reply"]
        predicted_best_reply = None
        if json_valid:
            predicted_best_reply = runtime_output["options"][runtime_output["best_option_index"]]["reply"]
        if gold_best_reply and predicted_best_reply == gold_best_reply:
            best_reply_match_count += 1
        note_parts: list[str] = []
        if runtime_changes:
            note_parts.append("canonicalized: " + "; ".join(runtime_changes))
        if runtime_errors:
            note_parts.append("runtime_errors: " + "; ".join(runtime_errors))
        elif strict_errors:
            note_parts.append("strict_only: " + "; ".join(strict_errors))
        rows.append(
            {
                "sample_id": sample_id,
                "json_valid": int(json_valid),
                "strict_json_valid": int(strict_json_valid),
                "canonicalized": int(bool(runtime_changes)),
                "option_count_ok": int(isinstance(runtime_output.get("options"), list) and len(runtime_output.get("options", [])) == 3),
                "best_index_ok": int(isinstance(runtime_output.get("best_option_index"), int) and 0 <= runtime_output.get("best_option_index", -1) <= 2),
                "formula_ok": int(formula_ok),
                "predicted_best_matches_gold_reply": int(bool(gold_best_reply and predicted_best_reply == gold_best_reply)),
                "analysis_score": "",
                "naturalness_score": "",
                "diversity_score": "",
                "ranking_score": "",
                "overclaim_flag": "",
                "notes": "; ".join(note_parts),
            }
        )
    summary = {
        "validation_mode": "runtime",
        "prediction_count": len(rows),
        "json_valid_count": valid_count,
        "json_valid_rate": round(valid_count / len(rows), 4) if rows else 0.0,
        "strict_valid_count": strict_valid_count,
        "strict_valid_rate": round(strict_valid_count / len(rows), 4) if rows else 0.0,
        "canonicalized_count": canonicalized_count,
        "canonicalized_rate": round(canonicalized_count / len(rows), 4) if rows else 0.0,
        "formula_match_count": formula_match_count,
        "formula_match_rate": round(formula_match_count / len(rows), 4) if rows else 0.0,
        "best_reply_match_count": best_reply_match_count,
        "best_reply_match_rate": round(best_reply_match_count / len(rows), 4) if rows else 0.0,
    }
    return rows, summary


def write_scoring_outputs(rows: list[dict], summary: dict, out_csv: Path, summary_json: Path) -> None:
    with out_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else [
            "sample_id", "json_valid", "strict_json_valid", "canonicalized", "option_count_ok", "best_index_ok", "formula_ok",
            "predicted_best_matches_gold_reply", "analysis_score", "naturalness_score",
            "diversity_score", "ranking_score", "overclaim_flag", "notes"
        ])
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    write_json(summary_json, summary)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate an auto-filled scoring sheet from model predictions.")
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--reviewed-dir", type=Path, default=REPO_ROOT / "data" / "reviewed")
    parser.add_argument("--out-csv", type=Path, default=None)
    parser.add_argument("--summary-json", type=Path, default=None)
    args = parser.parse_args()

    predictions = read_jsonl(args.predictions)
    out_csv = args.out_csv or args.predictions.with_name(f"{args.predictions.stem}_manual_review.csv")
    summary_json = args.summary_json or args.predictions.with_name(f"{args.predictions.stem}_summary.json")
    rows, summary = build_scoring_artifacts(predictions, args.reviewed_dir)
    write_scoring_outputs(rows, summary, out_csv, summary_json)
    print(f"Wrote scoring sheet to {out_csv}")
    print(f"Wrote summary to {summary_json}")


if __name__ == "__main__":
    main()
