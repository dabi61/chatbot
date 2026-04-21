from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.files import REPO_ROOT, timestamp_run_name, write_json  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a GGUF export manifest placeholder.")
    parser.add_argument("--checkpoint-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--quantizations", nargs="+", default=["q4_k_m", "q5_k_m", "q8_0"])
    args = parser.parse_args()

    run_name = timestamp_run_name("export", "gguf")
    output_dir = args.output_dir or (REPO_ROOT / "exports" / run_name)
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "checkpoint_dir": str(args.checkpoint_dir),
        "output_dir": str(output_dir),
        "quantizations": args.quantizations,
        "notes": [
            "This repo bootstrap does not execute llama.cpp conversion directly.",
            "Use this manifest to record the chosen checkpoint and planned quantization set."
        ],
    }
    write_json(output_dir / "export_manifest.json", manifest)
    print(f"Wrote GGUF export manifest to {output_dir / 'export_manifest.json'}")


if __name__ == "__main__":
    main()
