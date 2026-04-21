from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from _lib.model_runner import MockGoldModelRunner, SubprocessJsonModelRunner  # noqa: E402
from _lib.files import write_jsonl  # noqa: E402


class ModelRunnerTests(unittest.TestCase):
    def test_mock_gold_runner_returns_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            requests_path = Path(tmpdir) / "requests.jsonl"
            write_jsonl(
                requests_path,
                [
                    {
                        "sample_id": "sample_0001",
                        "prompt_version": "baseline_v1.txt",
                        "system_prompt": "x",
                        "input": {},
                    }
                ],
            )
            rows = MockGoldModelRunner(REPO_ROOT / "data" / "reviewed").predict_from_requests_path(requests_path)
            self.assertEqual(1, len(rows))
            self.assertEqual("mock_gold", rows[0]["mode"])
            self.assertIn("analysis", rows[0]["output"])

    def test_subprocess_json_runner_parses_stdout_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            runner_script = tmpdir_path / "runner.py"
            runner_script.write_text(
                "\n".join(
                    [
                        "import json, sys",
                        "request = json.load(sys.stdin)",
                        "sample_id = request['sample_id']",
                        "payload = {",
                        "  'analysis': {",
                        "    'intent': 'reply_after_delay',",
                        "    'mood_user': 'slightly_anxious',",
                        "    'mood_other': 'light_and_receptive',",
                        "    'user_style': 'self_conscious_but_friendly',",
                        "    'other_style': 'casual_and_easygoing',",
                        "    'signal_summary': sample_id,",
                        "    'confidence': 0.78",
                        "  },",
                        "  'options': [",
                        "    {'reply': 'a', 'rationale': 'ra', 'scores': {'relevance': 8, 'personal_fit': 8, 'naturalness': 8, 'tone_fit': 8}, 'total_score': 8.0},",
                        "    {'reply': 'b', 'rationale': 'rb', 'scores': {'relevance': 8, 'personal_fit': 8, 'naturalness': 8, 'tone_fit': 8}, 'total_score': 8.0},",
                        "    {'reply': 'c', 'rationale': 'rc', 'scores': {'relevance': 8, 'personal_fit': 8, 'naturalness': 8, 'tone_fit': 8}, 'total_score': 8.0}",
                        "  ],",
                        "  'best_option_index': 1",
                        "}",
                        "print(json.dumps(payload))",
                    ]
                ),
                encoding="utf-8",
            )
            requests_path = tmpdir_path / "requests.jsonl"
            write_jsonl(
                requests_path,
                [{"sample_id": "sample_0001", "prompt_version": "x", "system_prompt": "x", "input": {}}],
            )
            runner = SubprocessJsonModelRunner([sys.executable, str(runner_script)], timeout_seconds=5.0)
            rows = runner.predict_from_requests_path(requests_path)
            self.assertEqual(1, len(rows))
            self.assertEqual("subprocess_json", rows[0]["mode"])
            self.assertEqual("sample_0001", rows[0]["output"]["analysis"]["signal_summary"])

    def test_subprocess_json_runner_wraps_invalid_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)
            runner_script = tmpdir_path / "runner.py"
            runner_script.write_text("print('not json')\n", encoding="utf-8")
            requests_path = tmpdir_path / "requests.jsonl"
            write_jsonl(
                requests_path,
                [{"sample_id": "sample_0001", "prompt_version": "x", "system_prompt": "x", "input": {}}],
            )
            runner = SubprocessJsonModelRunner([sys.executable, str(runner_script)], timeout_seconds=5.0)
            rows = runner.predict_from_requests_path(requests_path)
            self.assertEqual("invalid_json_stdout", rows[0]["output"]["_runner_error"])


if __name__ == "__main__":
    unittest.main()
