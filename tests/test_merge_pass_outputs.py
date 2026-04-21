from __future__ import annotations

import sys
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from _lib.contracts import merge_pass_outputs  # noqa: E402


class MergePassOutputsTests(unittest.TestCase):
    def test_merge_success(self) -> None:
        pass1 = {
            "analysis": {
                "intent": "reply_after_delay",
                "mood_user": "slightly_anxious",
                "mood_other": "light_and_receptive",
                "user_style": "self_conscious_but_friendly",
                "other_style": "casual_and_easygoing",
                "signal_summary": "ok",
                "confidence": 0.78,
            },
            "options": [
                {"reply": "a", "rationale": "ra"},
                {"reply": "b", "rationale": "rb"},
                {"reply": "c", "rationale": "rc"},
            ],
        }
        pass2 = {
            "options": [
                {
                    "reply": "a",
                    "rationale": "ra",
                    "scores": {"relevance": 8, "personal_fit": 8, "naturalness": 8, "tone_fit": 8},
                    "total_score": 8.0,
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
                    "scores": {"relevance": 8, "personal_fit": 8, "naturalness": 8, "tone_fit": 8},
                    "total_score": 8.0,
                },
            ],
            "best_option_index": 1,
        }
        merged = merge_pass_outputs(pass1, pass2)
        self.assertEqual(merged["best_option_index"], 1)
        self.assertEqual(merged["options"][1]["reply"], "b")

    def test_merge_rejects_reply_mismatch(self) -> None:
        pass1 = {
            "analysis": {
                "intent": "reply_after_delay",
                "mood_user": "slightly_anxious",
                "mood_other": "light_and_receptive",
                "user_style": "self_conscious_but_friendly",
                "other_style": "casual_and_easygoing",
                "signal_summary": "ok",
                "confidence": 0.78,
            },
            "options": [
                {"reply": "a", "rationale": "ra"},
                {"reply": "b", "rationale": "rb"},
                {"reply": "c", "rationale": "rc"},
            ],
        }
        pass2 = {
            "options": [
                {
                    "reply": "x",
                    "rationale": "ra",
                    "scores": {"relevance": 8, "personal_fit": 8, "naturalness": 8, "tone_fit": 8},
                    "total_score": 8.0,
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
                    "scores": {"relevance": 8, "personal_fit": 8, "naturalness": 8, "tone_fit": 8},
                    "total_score": 8.0,
                },
            ],
            "best_option_index": 1,
        }
        with self.assertRaises(ValueError):
            merge_pass_outputs(pass1, pass2)


if __name__ == "__main__":
    unittest.main()
