from __future__ import annotations

from copy import deepcopy


PREFERRED_REPLY_LENGTHS = {"short", "medium"}
HUMOR_PREFERENCES = {"none", "light", "moderate"}
TONE_PREFERENCES = {"practical", "warm", "playful", "direct"}
DISLIKES = {"robotic", "too_long", "too_formal", "too_flirty", "too_generic"}
CONVERSATION_GOALS = {
    "keep_chat_natural",
    "test_interest",
    "reply_after_delay",
    "flirt_lightly",
    "avoid_overinvesting",
}
SPEAKERS = {"user", "other"}
INTENTS = {
    "keep_conversation_alive",
    "reply_after_delay",
    "test_interest",
    "recover_after_dry_reply",
    "clarify_signal",
    "light_flirt",
    "respond_to_flirt",
    "reengage_after_coldness",
    "avoid_overinvesting",
    "maintain_playful_tone",
}
MOOD_USERS = {
    "excited",
    "hopeful",
    "curious",
    "neutral",
    "slightly_anxious",
    "confused",
    "overthinking",
    "guarded",
    "playful",
    "disappointed",
}
MOOD_OTHERS = {
    "warm",
    "light_and_receptive",
    "playful",
    "polite_but_distant",
    "ambiguous",
    "dry",
    "low_effort",
    "engaged",
    "inconsistent",
    "neutral",
}
USER_STYLES = {
    "direct",
    "friendly",
    "playful",
    "self_conscious_but_friendly",
    "shy",
    "low_texting_effort",
    "expressive",
    "careful",
    "dry_humor",
    "flirty_light",
}
OTHER_STYLES = {
    "casual_and_easygoing",
    "short_replies",
    "playful",
    "engaged",
    "formal",
    "low_effort",
    "attentive",
    "inconsistent",
    "reserved",
    "warm_but_brief",
}
REVIEW_STATUS = {"draft", "reviewed", "approved", "rejected"}
SOURCE_TYPES = {"manual", "real", "synthetic_reviewed"}
SPLITS = {"train", "val", "test"}
CASE_CATEGORIES = {
    "warm_positive",
    "ambiguous",
    "dry_low_effort",
    "reply_after_delay",
    "light_flirt",
    "overthinking",
    "avoid_overinvesting",
    "mixed_signals",
}
SCORE_KEYS = ("relevance", "personal_fit", "naturalness", "tone_fit")


def compute_total_score(scores: dict) -> float:
    total = (
        0.35 * scores["relevance"]
        + 0.30 * scores["personal_fit"]
        + 0.25 * scores["naturalness"]
        + 0.10 * scores["tone_fit"]
    )
    return round(total, 2)


def _has_complete_numeric_scores(scores: dict) -> bool:
    return isinstance(scores, dict) and all(
        isinstance(scores.get(key), int) and 1 <= scores[key] <= 10 for key in SCORE_KEYS
    )


def canonicalize_final_output(payload: dict) -> tuple[dict, list[str]]:
    data = deepcopy(payload)
    changes: list[str] = []
    options = data.get("options")
    if isinstance(options, list):
        for index, option in enumerate(options):
            if not isinstance(option, dict):
                continue
            scores = option.get("scores")
            if not _has_complete_numeric_scores(scores):
                continue
            expected = compute_total_score(scores)
            current = option.get("total_score")
            if current != expected:
                option["total_score"] = expected
                if current is None:
                    changes.append(f"options[{index}].total_score backfilled to {expected}")
                else:
                    changes.append(f"options[{index}].total_score normalized from {current} to {expected}")
    return data, changes


def normalize_inference_input(payload: dict) -> dict:
    data = deepcopy(payload)
    profile = data.setdefault("user_profile", {})
    profile.setdefault("dislikes", [])
    profile.setdefault("conversation_goal", "keep_chat_natural")
    return data


def _require(condition: bool, message: str, errors: list[str]) -> None:
    if not condition:
        errors.append(message)


def _validate_profile(profile: dict, errors: list[str]) -> None:
    _require(isinstance(profile, dict), "user_profile must be an object", errors)
    if not isinstance(profile, dict):
        return
    _require(profile.get("preferred_reply_length") in PREFERRED_REPLY_LENGTHS, "preferred_reply_length is invalid", errors)
    _require(profile.get("humor_preference") in HUMOR_PREFERENCES, "humor_preference is invalid", errors)
    _require(profile.get("tone_preference") in TONE_PREFERENCES, "tone_preference is invalid", errors)
    dislikes = profile.get("dislikes", [])
    _require(isinstance(dislikes, list), "dislikes must be a list", errors)
    if isinstance(dislikes, list):
        for dislike in dislikes:
            _require(dislike in DISLIKES, f"dislike is invalid: {dislike}", errors)
    _require(profile.get("conversation_goal", "keep_chat_natural") in CONVERSATION_GOALS, "conversation_goal is invalid", errors)


def validate_inference_input(payload: dict) -> list[str]:
    data = normalize_inference_input(payload)
    errors: list[str] = []
    _require(isinstance(data, dict), "payload must be an object", errors)
    if not isinstance(data, dict):
        return errors
    _require(data.get("task") == "analyze_and_reply", "task must be analyze_and_reply", errors)
    _validate_profile(data.get("user_profile"), errors)
    history = data.get("conversation_history")
    _require(isinstance(history, list), "conversation_history must be a list", errors)
    if isinstance(history, list):
        _require(1 <= len(history) <= 10, "conversation_history must contain 1 to 10 messages", errors)
        for index, message in enumerate(history):
            _require(isinstance(message, dict), f"conversation_history[{index}] must be an object", errors)
            if not isinstance(message, dict):
                continue
            _require(message.get("speaker") in SPEAKERS, f"conversation_history[{index}].speaker is invalid", errors)
            text = message.get("text")
            _require(isinstance(text, str) and text.strip(), f"conversation_history[{index}].text must be a non-empty string", errors)
    return errors


def _validate_analysis(analysis: dict, errors: list[str]) -> None:
    _require(isinstance(analysis, dict), "analysis must be an object", errors)
    if not isinstance(analysis, dict):
        return
    _require(analysis.get("intent") in INTENTS, "analysis.intent is invalid", errors)
    _require(analysis.get("mood_user") in MOOD_USERS, "analysis.mood_user is invalid", errors)
    _require(analysis.get("mood_other") in MOOD_OTHERS, "analysis.mood_other is invalid", errors)
    _require(analysis.get("user_style") in USER_STYLES, "analysis.user_style is invalid", errors)
    _require(analysis.get("other_style") in OTHER_STYLES, "analysis.other_style is invalid", errors)
    signal = analysis.get("signal_summary")
    _require(isinstance(signal, str) and signal.strip(), "analysis.signal_summary must be a non-empty string", errors)
    confidence = analysis.get("confidence")
    _require(isinstance(confidence, (int, float)) and 0.0 <= float(confidence) <= 1.0, "analysis.confidence must be within [0, 1]", errors)


def _validate_option_base(option: dict, index: int, errors: list[str]) -> None:
    _require(isinstance(option, dict), f"options[{index}] must be an object", errors)
    if not isinstance(option, dict):
        return
    reply = option.get("reply")
    rationale = option.get("rationale")
    _require(isinstance(reply, str) and reply.strip(), f"options[{index}].reply must be a non-empty string", errors)
    _require(isinstance(rationale, str) and rationale.strip(), f"options[{index}].rationale must be a non-empty string", errors)


def validate_pass_1_output(payload: dict) -> list[str]:
    errors: list[str] = []
    _require(isinstance(payload, dict), "payload must be an object", errors)
    if not isinstance(payload, dict):
        return errors
    _validate_analysis(payload.get("analysis"), errors)
    options = payload.get("options")
    _require(isinstance(options, list) and len(options) == 3, "options must contain exactly 3 items", errors)
    if isinstance(options, list):
        for index, option in enumerate(options):
            _validate_option_base(option, index, errors)
    return errors


def _validate_scores(scores: dict, index: int, errors: list[str]) -> None:
    _require(isinstance(scores, dict), f"options[{index}].scores must be an object", errors)
    if not isinstance(scores, dict):
        return
    for key in SCORE_KEYS:
        value = scores.get(key)
        _require(isinstance(value, int) and 1 <= value <= 10, f"options[{index}].scores.{key} must be an integer in [1, 10]", errors)


def validate_pass_2_output(payload: dict) -> list[str]:
    errors: list[str] = []
    _require(isinstance(payload, dict), "payload must be an object", errors)
    if not isinstance(payload, dict):
        return errors
    options = payload.get("options")
    _require(isinstance(options, list) and len(options) == 3, "options must contain exactly 3 items", errors)
    if isinstance(options, list):
        for index, option in enumerate(options):
            _validate_option_base(option, index, errors)
            if not isinstance(option, dict):
                continue
            _validate_scores(option.get("scores"), index, errors)
            total = option.get("total_score")
            _require(isinstance(total, (int, float)), f"options[{index}].total_score must be numeric", errors)
            scores = option.get("scores")
            if isinstance(scores, dict) and isinstance(total, (int, float)):
                expected = compute_total_score(scores)
                _require(round(float(total), 2) == expected, f"options[{index}].total_score does not match score formula", errors)
    index = payload.get("best_option_index")
    _require(isinstance(index, int) and 0 <= index <= 2, "best_option_index must be an integer in [0, 2]", errors)
    return errors


def validate_final_output(payload: dict) -> list[str]:
    errors = validate_pass_1_output(payload)
    errors.extend(validate_pass_2_output(payload))
    return errors


def validate_reviewed_sample(payload: dict) -> list[str]:
    errors: list[str] = []
    _require(isinstance(payload, dict), "reviewed sample must be an object", errors)
    if not isinstance(payload, dict):
        return errors
    metadata = payload.get("metadata")
    _require(isinstance(metadata, dict), "metadata must be an object", errors)
    if isinstance(metadata, dict):
        _require(isinstance(metadata.get("sample_id"), str) and metadata["sample_id"].strip(), "metadata.sample_id is required", errors)
        _require(metadata.get("source_type") in SOURCE_TYPES, "metadata.source_type is invalid", errors)
        _require(isinstance(metadata.get("source_batch"), str) and metadata["source_batch"].strip(), "metadata.source_batch is required", errors)
        _require(isinstance(metadata.get("version"), str) and metadata["version"].strip(), "metadata.version is required", errors)
        _require(metadata.get("split") in SPLITS, "metadata.split is invalid", errors)
        _require(metadata.get("case_category") in CASE_CATEGORIES, "metadata.case_category is invalid", errors)
        _require(metadata.get("review_status") in REVIEW_STATUS, "metadata.review_status is invalid", errors)
    errors.extend(validate_inference_input(payload.get("input", {})))
    errors.extend(validate_final_output(payload.get("output", {})))
    return errors


def validate_sft_record(payload: dict) -> list[str]:
    errors: list[str] = []
    messages = payload.get("messages")
    _require(isinstance(messages, list) and len(messages) >= 3, "messages must contain at least 3 items", errors)
    if isinstance(messages, list):
        for index, message in enumerate(messages):
            _require(isinstance(message, dict), f"messages[{index}] must be an object", errors)
            if not isinstance(message, dict):
                continue
            _require(message.get("role") in {"system", "user", "assistant"}, f"messages[{index}].role is invalid", errors)
            _require(isinstance(message.get("content"), str) and message["content"].strip(), f"messages[{index}].content must be a non-empty string", errors)
    return errors


def validate_preference_record(payload: dict) -> list[str]:
    errors: list[str] = []
    for field, roles in (("prompt", {"system", "user"}), ("chosen", {"assistant"}), ("rejected", {"assistant"})):
        messages = payload.get(field)
        _require(isinstance(messages, list) and len(messages) >= 1, f"{field} must contain at least 1 message", errors)
        if isinstance(messages, list):
            for index, message in enumerate(messages):
                _require(isinstance(message, dict), f"{field}[{index}] must be an object", errors)
                if not isinstance(message, dict):
                    continue
                _require(message.get("role") in roles, f"{field}[{index}].role is invalid", errors)
                _require(isinstance(message.get("content"), str) and message["content"].strip(), f"{field}[{index}].content must be a non-empty string", errors)
    return errors


def merge_pass_outputs(pass_1_output: dict, pass_2_output: dict) -> dict:
    errors = validate_pass_1_output(pass_1_output)
    errors.extend(validate_pass_2_output(pass_2_output))
    if errors:
        raise ValueError("; ".join(errors))
    merged_options = []
    for index, (left, right) in enumerate(zip(pass_1_output["options"], pass_2_output["options"], strict=True)):
        if left["reply"] != right["reply"]:
            raise ValueError(f"reply mismatch at option index {index}")
        if left["rationale"] != right["rationale"]:
            raise ValueError(f"rationale mismatch at option index {index}")
        merged_options.append(
            {
                "reply": left["reply"],
                "rationale": left["rationale"],
                "scores": right["scores"],
                "total_score": round(float(right["total_score"]), 2),
            }
        )
    return {
        "analysis": pass_1_output["analysis"],
        "options": merged_options,
        "best_option_index": pass_2_output["best_option_index"],
    }
