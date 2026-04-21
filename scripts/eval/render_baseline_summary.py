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
                "> Đây là mock baseline run dùng gold outputs từ reviewed set, không phải output từ model thật.",
                "",
            ]
        )
    lines.extend(
        [
            "## Kết quả chính",
            "",
            f"- prediction_count: `{summary.get('prediction_count', 0)}`",
            f"- json_valid_count: `{summary.get('json_valid_count', 0)}`",
            f"- json_valid_rate: `{summary.get('json_valid_rate', 0.0)}`",
            f"- formula_match_count: `{summary.get('formula_match_count', 0)}`",
            f"- formula_match_rate: `{summary.get('formula_match_rate', 0.0)}`",
            f"- best_reply_match_count: `{summary.get('best_reply_match_count', 0)}`",
            f"- best_reply_match_rate: `{summary.get('best_reply_match_rate', 0.0)}`",
            "",
            "## Diễn giải",
            "",
        ]
    )
    if is_mock_run:
        lines.extend(
            [
                "- Mục tiêu của run này là kiểm tra pipeline baseline và scoring artifacts, không phải đo chất lượng model.",
                "- Nếu các tỷ lệ đều cao, điều đó xác nhận contract, validator và scoring flow đang khớp nhau.",
                "- Cần thay mock predictions bằng output từ model thật trước khi dùng run này để ra quyết định về training.",
            ]
        )
    else:
        lines.extend(
            [
                "- Dùng file này để ghi nhận chất lượng baseline thực tế của model.",
                "- Hãy đọc cùng `baseline_eval_v1.csv` và `error_analysis_v1.md` để quyết định bước train tiếp theo.",
            ]
        )
    lines.extend(["", "## Việc tiếp theo", ""])
    if is_mock_run:
        lines.append("- Khi có model runner thật, chạy lại baseline trên cùng requests.jsonl và ghi đè artifacts mock này.")
    else:
        lines.append("- Gom lỗi chính thành format / analysis / generation / ranking trước khi vào SFT.")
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
