from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.contracts import validate_reviewed_sample  # noqa: E402
from _lib.files import read_json  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate a reviewed sample against repo contracts.")
    parser.add_argument("--file", type=Path, required=True)
    args = parser.parse_args()

    payload = read_json(args.file)
    errors = validate_reviewed_sample(payload)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        raise SystemExit(1)
    print(f"{args.file} is a valid reviewed sample")


if __name__ == "__main__":
    main()
