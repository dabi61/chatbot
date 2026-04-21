from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.files import read_text, write_json  # noqa: E402
from _lib.runtime_processor import load_runtime_defaults, process_runtime_output  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Process raw model output using the Android runtime parse flow.")
    parser.add_argument("--input", type=Path, required=True, help="Path to raw model output text.")
    parser.add_argument("--out", type=Path, required=True, help="Path to write the processed runtime envelope JSON.")
    parser.add_argument("--runtime-defaults", type=Path, default=None, help="Override runtime_defaults.json path.")
    parser.add_argument("--reformatted-file", type=Path, default=None, help="Optional reformat model output text.")
    args = parser.parse_args()

    runtime_defaults = load_runtime_defaults(args.runtime_defaults)
    result = process_runtime_output(
        raw_text=read_text(args.input),
        runtime_defaults=runtime_defaults,
        reformatted_text=read_text(args.reformatted_file) if args.reformatted_file else None,
    )
    write_json(args.out, result)
    print(f"Wrote runtime processing result to {args.out}")
    print(f"status={result['status']} stage_used={result['stage_used']}")


if __name__ == "__main__":
    main()
