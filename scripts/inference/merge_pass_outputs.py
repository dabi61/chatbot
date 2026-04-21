from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.contracts import merge_pass_outputs  # noqa: E402
from _lib.files import read_json, write_json  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge pass 1 and pass 2 outputs into final output.")
    parser.add_argument("--pass1", type=Path, required=True)
    parser.add_argument("--pass2", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    merged = merge_pass_outputs(read_json(args.pass1), read_json(args.pass2))
    write_json(args.out, merged)
    print(f"Wrote merged output to {args.out}")


if __name__ == "__main__":
    main()
