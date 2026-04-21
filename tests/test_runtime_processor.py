from __future__ import annotations

import json
import sys
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from _lib.runtime_processor import load_runtime_defaults, process_runtime_output  # noqa: E402


def build_valid_payload() -> dict:
    return {
        "analysis": {
            "intent": "reply_after_delay",
            "mood_user": "neutral",
            "mood_other": "neutral",
            "user_style": "casual",
            "other_style": "casual",
            "signal_summary": "ok",
            "confidence": 0.8,
        },
        "options": [
            {
                "reply": "a",
                "rationale": "ra",
                "scores": {"relevance": 9, "personal_fit": 9, "naturalness": 9, "tone_fit": 9},
                "total_score": 9.0,
            },
            {
                "reply": "b",
                "rationale": "rb",
                "scores": {"relevance": 8, "personal_fit": 8, "naturalness": 8, "tone_fit": 8},
                "total_score": 8.0,
            },
            {
                "reply": "c",
                "rationale": "rc",
                "scores": {"relevance": 7, "personal_fit": 7, "naturalness": 7, "tone_fit": 7},
                "total_score": 7.0,
            },
        ],
        "best_option_index": 0,
    }


class RuntimeProcessorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.runtime_defaults = load_runtime_defaults()

    def test_process_runtime_output_accepts_strict_valid_json(self) -> None:
        result = process_runtime_output(json.dumps(build_valid_payload()), self.runtime_defaults)
        self.assertEqual("ok", result["status"])
        self.assertEqual("strict", result["stage_used"])
        self.assertEqual([], result["changes"])

    def test_process_runtime_output_soft_repairs_preamble_text(self) -> None:
        raw = "model output:\n" + json.dumps(build_valid_payload()) + "\nthanks"
        result = process_runtime_output(raw, self.runtime_defaults)
        self.assertEqual("ok", result["status"])
        self.assertEqual("soft_repair", result["stage_used"])

    def test_process_runtime_output_canonicalizes_missing_total_scores(self) -> None:
        payload = build_valid_payload()
        for option in payload["options"]:
            option.pop("total_score")
        result = process_runtime_output(json.dumps(payload), self.runtime_defaults)
        self.assertEqual("ok", result["status"])
        self.assertEqual("canonicalize_final_output", result["stage_used"])
        self.assertEqual(3, len(result["changes"]))

    def test_process_runtime_output_returns_reply_only_fallback_when_reply_can_be_extracted(self) -> None:
        raw = '{"options":[{"reply":"xin chao"'
        result = process_runtime_output(raw, self.runtime_defaults)
        self.assertEqual("reply_only_fallback", result["status"])
        self.assertEqual("xin chao", result["payload"]["reply"])
        self.assertEqual("fallback", result["payload"]["source"])

    def test_process_runtime_output_returns_controlled_error_when_no_reply_can_be_extracted(self) -> None:
        result = process_runtime_output("not json at all", self.runtime_defaults)
        self.assertEqual("controlled_error", result["status"])
        self.assertEqual("controlled_error", result["stage_used"])

    def test_process_runtime_output_uses_reformatted_text_once_when_provided(self) -> None:
        result = process_runtime_output(
            raw_text="not json at all",
            runtime_defaults=self.runtime_defaults,
            reformatted_text=json.dumps(build_valid_payload()),
        )
        self.assertEqual("ok", result["status"])
        self.assertEqual("reformat_once", result["stage_used"])
        self.assertTrue(result["reformat_attempted"])
        self.assertTrue(result["reformat_used"])


if __name__ == "__main__":
    unittest.main()
