from __future__ import annotations

import sys
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from _lib.schema_contracts import validate_payload_against_schema, validate_payload_runtime  # noqa: E402


class SchemaContractsTests(unittest.TestCase):
    def test_runtime_validation_backfills_missing_total_score(self) -> None:
        payload = {
            "analysis": {
                "intent": "continue_conversation",
                "mood_user": "neutral",
                "mood_other": "neutral",
                "user_style": "neutral",
                "other_style": "neutral",
                "signal_summary": "ok",
                "confidence": 0.7,
            },
            "options": [
                {
                    "reply": "a",
                    "rationale": "r",
                    "scores": {"relevance": 9, "personal_fit": 9, "naturalness": 9, "tone_fit": 9},
                },
                {
                    "reply": "b",
                    "rationale": "r",
                    "scores": {"relevance": 8, "personal_fit": 8, "naturalness": 8, "tone_fit": 8},
                },
                {
                    "reply": "c",
                    "rationale": "r",
                    "scores": {"relevance": 7, "personal_fit": 7, "naturalness": 7, "tone_fit": 7},
                },
            ],
            "best_option_index": 1,
        }
        candidate, changes, errors = validate_payload_runtime("final", payload)
        self.assertEqual(errors, [])
        self.assertEqual(len(changes), 3)
        self.assertEqual(candidate["options"][0]["total_score"], 9.0)

    def test_schema_validation_rejects_missing_total_score_without_runtime_canonicalization(self) -> None:
        payload = {
            "analysis": {
                "intent": "continue_conversation",
                "mood_user": "neutral",
                "mood_other": "neutral",
                "user_style": "neutral",
                "other_style": "neutral",
                "signal_summary": "ok",
                "confidence": 0.7,
            },
            "options": [
                {
                    "reply": "a",
                    "rationale": "r",
                    "scores": {"relevance": 9, "personal_fit": 9, "naturalness": 9, "tone_fit": 9},
                }
            ] * 3,
            "best_option_index": 1,
        }
        errors = validate_payload_against_schema("final", payload)
        self.assertTrue(any("total_score" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
