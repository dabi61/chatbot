from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.files import read_json  # noqa: E402


def render_summary(summary: dict, title: str, is_mock_run: bool) -> str:
    lines = [f"# {title}", ""]
    if is_mock_run:
        lines.extend(
            [
                "> Day la mock baseline run dung gold outputs tu reviewed set, khong phai output tu model that.",
                "",
            ]
        )
    lines.extend(
        [
            "## Ket Qua Chinh",
            "",
            f"- validation_mode: `{summary.get('validation_mode', 'strict')}`",
            f"- prediction_count: `{summary.get('prediction_count', 0)}`",
            f"- json_valid_count: `{summary.get('json_valid_count', 0)}`",
            f"- json_valid_rate: `{summary.get('json_valid_rate', 0.0)}`",
            f"- strict_valid_count: `{summary.get('strict_valid_count', 0)}`",
            f"- strict_valid_rate: `{summary.get('strict_valid_rate', 0.0)}`",
            f"- canonicalized_count: `{summary.get('canonicalized_count', 0)}`",
            f"- canonicalized_rate: `{summary.get('canonicalized_rate', 0.0)}`",
            f"- formula_match_count: `{summary.get('formula_match_count', 0)}`",
            f"- formula_match_rate: `{summary.get('formula_match_rate', 0.0)}`",
            f"- best_reply_match_count: `{summary.get('best_reply_match_count', 0)}`",
            f"- best_reply_match_rate: `{summary.get('best_reply_match_rate', 0.0)}`",
            "",
            "## Dien Giai",
            "",
        ]
    )
    if is_mock_run:
        lines.extend(
            [
                "- Muc tieu cua run nay la kiem tra pipeline baseline va scoring artifacts, khong phai do chat luong model.",
                "- Neu cac ty le deu cao, dieu do xac nhan contract, validator va scoring flow dang khop nhau.",
                "- Can thay mock predictions bang output tu model that truoc khi dung run nay de ra quyet dinh ve training.",
            ]
        )
    else:
        lines.extend(
            [
                "- Json_valid_count phan anh runtime validation sau canonicalization, gan voi behavior san pham hon.",
                "- Strict_valid_count giu lai de biet output nao van fail validator taxonomy-aware khi audit offline.",
                "- Canonicalized_count cho biet co bao nhieu outputs can engineering fix nho truoc khi vao runtime contract cuoi.",
            ]
        )
    lines.extend(["", "## Viec Tiep Theo", ""])
    if is_mock_run:
        lines.append("- Khi co model runner that, chay lai baseline tren cung requests.jsonl va ghi de artifacts mock nay.")
    else:
        lines.append("- Gom loi chinh thanh format / analysis / generation / ranking truoc khi vao SFT.")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a markdown baseline summary from summary JSON.")
    parser.add_argument("--summary-json", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--title", default="Baseline Eval Summary")
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()

    content = render_summary(read_json(args.summary_json), args.title, args.mock)
    args.out.write_text(content, encoding="utf-8")
    print(f"Wrote markdown summary to {args.out}")


if __name__ == "__main__":
    main()
