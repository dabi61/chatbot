from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _lib.files import REPO_ROOT, read_json, write_json, write_jsonl  # noqa: E402
from _lib.model_runner import MockGoldModelRunner, ModelRunner, SubprocessJsonModelRunner  # noqa: E402
from render_baseline_summary import render_summary  # noqa: E402
from score_outputs import build_scoring_artifacts, write_scoring_outputs  # noqa: E402
from write_error_analysis_stub import render_stub  # noqa: E402


def latest_baseline_run_dir(root: Path) -> Path:
    candidates = sorted((root / "runs" / "baseline").glob("*"), key=lambda p: p.stat().st_mtime, reverse=True)
    directories = [path for path in candidates if path.is_dir()]
    if not directories:
        raise FileNotFoundError("No baseline run directory found.")
    return directories[0]


def make_runner(backend: str, reviewed_dir: Path, command: list[str] | None, timeout_seconds: float) -> ModelRunner:
    if backend == "mock":
        return MockGoldModelRunner(reviewed_dir)
    if backend == "command":
        return SubprocessJsonModelRunner(command=command or [], timeout_seconds=timeout_seconds)
    raise ValueError(f"Unsupported backend: {backend}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Execute a prepared baseline run with a configured runner backend.")
    parser.add_argument("--run-dir", type=Path, default=None)
    parser.add_argument("--reviewed-dir", type=Path, default=REPO_ROOT / "data" / "reviewed")
    parser.add_argument("--backend", choices=["mock", "command"], default="mock")
    parser.add_argument("--command", nargs="+", default=None, help="Command backend: program and args. Reads request JSON on stdin, writes final output JSON to stdout.")
    parser.add_argument("--timeout-seconds", type=float, default=60.0)
    parser.add_argument("--predictions-file", default=None, help="Override prediction file name.")
    args = parser.parse_args()

    run_dir = args.run_dir or latest_baseline_run_dir(REPO_ROOT)
    requests_path = run_dir / "requests.jsonl"
    predictions_name = args.predictions_file or ("mock_predictions.jsonl" if args.backend == "mock" else "predictions.jsonl")
    predictions_path = run_dir / predictions_name

    runner = make_runner(args.backend, args.reviewed_dir, args.command, args.timeout_seconds)
    predictions = runner.predict_from_requests_path(requests_path)
    write_jsonl(predictions_path, predictions)

    rows, summary = build_scoring_artifacts(predictions, args.reviewed_dir)
    write_scoring_outputs(rows, summary, run_dir / "baseline_eval_v1.csv", run_dir / "baseline_eval_summary.json")
    (run_dir / "baseline_eval_summary.md").write_text(
        render_summary(summary, "Baseline Eval Summary", args.backend == "mock"),
        encoding="utf-8",
    )
    (run_dir / "error_analysis_v1.md").write_text(
        render_stub(args.backend == "mock"),
        encoding="utf-8",
    )

    manifest = read_json(run_dir / "manifest.json")
    manifest["execution"] = {
        "backend": args.backend,
        "predictions_file": predictions_name,
        "timeout_seconds": args.timeout_seconds,
        "command": args.command or [],
    }
    write_json(run_dir / "manifest.json", manifest)
    print(f"Executed baseline run in {run_dir}")


if __name__ == "__main__":
    main()
