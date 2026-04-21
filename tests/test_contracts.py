from __future__ import annotations

import sys
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from _lib.contracts import compute_total_score, normalize_inference_input, validate_final_output, validate_inference_input  # noqa: E402


class ContractTests(unittest.TestCase):
    def test_normalize_input_sets_defaults(self) -> None:
        payload = {
            "task": "analyze_and_reply",
            "user_profile": {
                "preferred_reply_length": "short",
                "humor_preference": "light",
                "tone_preference": "practical",
            },
            "conversation_history": [{"speaker": "user", "text": "hello"}],
        }
        normalized = normalize_inference_input(payload)
        self.assertEqual(normalized["user_profile"]["dislikes"], [])
        self.assertEqual(normalized["user_profile"]["conversation_goal"], "keep_chat_natural")

    def test_inference_input_validation_accepts_normalized_payload(self) -> None:
        payload = {
            "task": "analyze_and_reply",
            "user_profile": {
                "preferred_reply_length": "short",
                "humor_preference": "light",
                "tone_preference": "practical",
                "dislikes": ["robotic"],
                "conversation_goal": "keep_chat_natural",
            },
            "conversation_history": [{"speaker": "user", "text": "hello"}],
        }
        self.assertEqual(validate_inference_input(payload), [])

    def test_compute_total_score_rounds_to_two_decimals(self) -> None:
        scores = {"relevance": 8, "personal_fit": 9, "naturalness": 8, "tone_fit": 9}
        self.assertEqual(compute_total_score(scores), 8.4)

    def test_final_output_validation_rejects_bad_best_option(self) -> None:
        payload = {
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
                {
                    "reply": "a",
                    "rationale": "r",
                    "scores": {"relevance": 8, "personal_fit": 8, "naturalness": 8, "tone_fit": 8},
                    "total_score": 8.0,
                }
            ] * 3,
            "best_option_index": 4,
        }
        errors = validate_final_output(payload)
        self.assertTrue(any("best_option_index" in err for err in errors))


if __name__ == "__main__":
    unittest.main()
