from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from .contracts import validate_reviewed_sample
from .files import read_json, read_jsonl


def load_gold_outputs(reviewed_dir: Path) -> dict[str, dict]:
    gold: dict[str, dict] = {}
    for path in sorted(reviewed_dir.glob("sample_*.json")):
        payload = read_json(path)
        errors = validate_reviewed_sample(payload)
        if errors:
            raise ValueError(f"{path}: {'; '.join(errors)}")
        if payload["metadata"]["review_status"] == "approved":
            gold[payload["metadata"]["sample_id"]] = payload["output"]
    return gold


def build_mock_predictions(requests_path: Path, reviewed_dir: Path) -> list[dict]:
    requests = read_jsonl(requests_path)
    gold_outputs = load_gold_outputs(reviewed_dir)
    rows: list[dict] = []
    for request in requests:
        sample_id = request["sample_id"]
        if sample_id not in gold_outputs:
            raise ValueError(f"Missing gold output for sample_id={sample_id}")
        rows.append(
            {
                "sample_id": sample_id,
                "mode": "mock_gold",
                "output": deepcopy(gold_outputs[sample_id]),
            }
        )
    return rows
