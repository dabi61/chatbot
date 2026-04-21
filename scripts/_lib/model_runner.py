from __future__ import annotations

import json
import subprocess
from abc import ABC, abstractmethod
from pathlib import Path

from .baseline_mock import build_mock_predictions
from .files import read_jsonl


class ModelRunner(ABC):
    backend_name = "base"

    @abstractmethod
    def predict_from_requests_path(self, requests_path: Path) -> list[dict]:
        raise NotImplementedError


class MockGoldModelRunner(ModelRunner):
    backend_name = "mock_gold"

    def __init__(self, reviewed_dir: Path) -> None:
        self.reviewed_dir = reviewed_dir

    def predict_from_requests_path(self, requests_path: Path) -> list[dict]:
        return build_mock_predictions(requests_path, self.reviewed_dir)


class SubprocessJsonModelRunner(ModelRunner):
    backend_name = "subprocess_json"

    def __init__(self, command: list[str], timeout_seconds: float = 60.0, cwd: Path | None = None) -> None:
        if not command:
            raise ValueError("command backend requires a non-empty command")
        self.command = command
        self.timeout_seconds = timeout_seconds
        self.cwd = cwd

    def predict_from_requests_path(self, requests_path: Path) -> list[dict]:
        requests = read_jsonl(requests_path)
        rows: list[dict] = []
        for request in requests:
            sample_id = request.get("sample_id")
            try:
                completed = subprocess.run(
                    self.command,
                    input=json.dumps(request, ensure_ascii=False),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=self.timeout_seconds,
                    cwd=str(self.cwd) if self.cwd else None,
                    check=False,
                )
                stdout = completed.stdout.strip()
                stderr = completed.stderr.strip()
                if completed.returncode != 0:
                    rows.append(
                        {
                            "sample_id": sample_id,
                            "mode": self.backend_name,
                            "output": {
                                "_runner_error": "non_zero_exit",
                                "_exit_code": completed.returncode,
                                "_stderr": stderr,
                                "_stdout": stdout,
                            },
                        }
                    )
                    continue
                try:
                    payload = json.loads(stdout)
                except json.JSONDecodeError:
                    rows.append(
                        {
                            "sample_id": sample_id,
                            "mode": self.backend_name,
                            "output": {
                                "_runner_error": "invalid_json_stdout",
                                "_stderr": stderr,
                                "_stdout": stdout,
                            },
                        }
                    )
                    continue
                rows.append(
                    {
                        "sample_id": sample_id,
                        "mode": self.backend_name,
                        "output": payload,
                    }
                )
            except subprocess.TimeoutExpired:
                rows.append(
                    {
                        "sample_id": sample_id,
                        "mode": self.backend_name,
                        "output": {
                            "_runner_error": "timeout",
                            "_timeout_seconds": self.timeout_seconds,
                        },
                    }
                )
        return rows
