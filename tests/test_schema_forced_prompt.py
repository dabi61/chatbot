from __future__ import annotations

from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]


class SchemaForcedPromptTests(unittest.TestCase):
    def test_schema_forced_prompt_mentions_canonical_fields(self) -> None:
        prompt = (REPO_ROOT / "configs" / "prompts" / "baseline_schema_forced_v1.txt").read_text(encoding="utf-8")
        self.assertIn("analysis.signal_summary", prompt)
        self.assertIn("options[0..2].scores.relevance", prompt)
        self.assertIn("best_option_index", prompt)
        self.assertIn("response", prompt)
        self.assertIn("reason", prompt)
        self.assertIn("score", prompt)

    def test_schema_forced_training_config_sets_generation_budget(self) -> None:
        config_text = (REPO_ROOT / "configs" / "training" / "sft_v1_schema_forced.yaml").read_text(encoding="utf-8")
        self.assertIn("generation:", config_text)
        self.assertIn("max_new_tokens: 384", config_text)


if __name__ == "__main__":
    unittest.main()
