from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.contracts import canonicalize_final_output, validate_final_output  # noqa: E402
from _lib.files import read_json, write_json  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Canonicalize a final output JSON payload.")
    parser.add_argument("--file", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--validate", action="store_true", help="Validate the canonicalized payload before exiting.")
    args = parser.parse_args()

    payload = read_json(args.file)
    canonicalized, changes = canonicalize_final_output(payload)
    write_json(args.out, canonicalized)

    if changes:
        for change in changes:
            print(f"CHANGE: {change}")
    else:
        print("CHANGE: no canonicalization changes were needed")

    if args.validate:
        errors = validate_final_output(canonicalized)
        if errors:
            for error in errors:
                print(f"ERROR: {error}")
            raise SystemExit(1)
        print(f"{args.out} is valid for kind=final")

    print(f"Wrote canonicalized output to {args.out}")


if __name__ == "__main__":
    main()
