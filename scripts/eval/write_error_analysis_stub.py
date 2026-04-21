from __future__ import annotations

import argparse
from pathlib import Path


def render_stub(mock: bool) -> str:
    lines = ["# Error Analysis", ""]
    if mock:
        lines.extend(
            [
                "Run này dùng mock predictions lấy từ gold reviewed outputs.",
                "Vì vậy file này chỉ là placeholder để giữ đúng artifact contract của baseline phase.",
                "",
                "## Trạng thái",
                "",
                "- Chưa có error analysis thật vì chưa có output từ model.",
                "- Pipeline đã chạy được tới bước tạo requests, predictions, scoring CSV và summary markdown.",
                "",
                "## Việc cần làm khi có model thật",
                "",
                "- Chạy baseline trên cùng `requests.jsonl`.",
                "- Dùng `score_outputs.py` để tạo scoring sheet mới.",
                "- Phân loại lỗi theo 4 nhóm: format, analysis, generation, ranking.",
                "",
            ]
        )
    else:
        lines.extend(
            [
                "Điền file này sau khi đã review outputs từ model thật.",
                "",
                "## Nhóm lỗi",
                "",
                "- format",
                "- analysis",
                "- generation",
                "- ranking",
                "",
            ]
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Write an error analysis stub markdown file.")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()

    args.out.write_text(render_stub(args.mock), encoding="utf-8")
    print(f"Wrote error analysis stub to {args.out}")


if __name__ == "__main__":
    main()
