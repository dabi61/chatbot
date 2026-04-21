from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.contracts import (  # noqa: E402
    validate_final_output,
    validate_inference_input,
    validate_pass_1_output,
    validate_pass_2_output,
)
from _lib.files import read_json  # noqa: E402


VALIDATORS = {
    "input": validate_inference_input,
    "pass1": validate_pass_1_output,
    "pass2": validate_pass_2_output,
    "final": validate_final_output,
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate a JSON payload against repo contracts.")
    parser.add_argument("--kind", choices=sorted(VALIDATORS.keys()), required=True)
    parser.add_argument("--file", type=Path, required=True)
    args = parser.parse_args()

    payload = read_json(args.file)
    errors = VALIDATORS[args.kind](payload)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        raise SystemExit(1)
    print(f"{args.file} is valid for kind={args.kind}")


if __name__ == "__main__":
    main()
