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
from _lib.schema_contracts import validate_payload_against_schema, validate_payload_runtime  # noqa: E402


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
    parser.add_argument(
        "--mode",
        choices=("runtime", "schema", "strict"),
        default="runtime",
        help="runtime canonicalizes final output then validates by JSON Schema; schema validates by JSON Schema only; strict uses taxonomy-aware Python validators.",
    )
    args = parser.parse_args()

    payload = read_json(args.file)
    changes: list[str] = []
    if args.mode == "strict":
        errors = VALIDATORS[args.kind](payload)
    elif args.mode == "schema":
        errors = validate_payload_against_schema(args.kind, payload)
    else:
        _, changes, errors = validate_payload_runtime(args.kind, payload)

    for change in changes:
        print(f"CHANGE: {change}")
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        raise SystemExit(1)
    print(f"{args.file} is valid for kind={args.kind} mode={args.mode}")


if __name__ == "__main__":
    main()
