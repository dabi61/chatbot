from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.files import REPO_ROOT, read_json, write_json  # noqa: E402


def init_benchmark_template(run_dir: Path, out_path: Path | None = None) -> Path:
    template_path = REPO_ROOT / "configs" / "android" / "benchmark_results_template.json"
    template = read_json(template_path)
    out_path = out_path or (run_dir / "android_benchmark_results.json")
    write_json(out_path, template)
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize an Android benchmark results template for a run.")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()

    out_path = init_benchmark_template(args.run_dir, args.out)
    print(f"Wrote benchmark template to {out_path}")


if __name__ == "__main__":
    main()
