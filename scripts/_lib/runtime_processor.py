from __future__ import annotations

import json
import re
from json import JSONDecodeError
from pathlib import Path

from _lib.contracts import canonicalize_final_output
from _lib.files import REPO_ROOT, read_json
from _lib.schema_contracts import validate_payload_against_schema


DEFAULT_RUNTIME_DEFAULTS_PATH = REPO_ROOT / "configs" / "android" / "runtime_defaults.json"
SPECIAL_TOKENS = ("<|im_end|>", "<|endoftext|>")
REPLY_PATTERN = re.compile(r'"reply"\s*:\s*"((?:\\.|[^"\\])*)"')


def load_runtime_defaults(path: Path | None = None) -> dict:
    return read_json(path or DEFAULT_RUNTIME_DEFAULTS_PATH)


def strip_special_tokens(text: str) -> str:
    cleaned = text.strip()
    changed = True
    while changed:
        changed = False
        for token in SPECIAL_TOKENS:
            if cleaned.endswith(token):
                cleaned = cleaned[: -len(token)].rstrip()
                changed = True
    return cleaned


def _parse_as_object(candidate: str) -> tuple[dict | None, list[str]]:
    try:
        payload = json.loads(candidate)
    except JSONDecodeError as exc:
        return None, [f"JSON decode error: {exc.msg} at position {exc.pos}"]
    if not isinstance(payload, dict):
        return None, [f"Top-level JSON value must be an object, got {type(payload).__name__}"]
    return payload, []


def strict_parse_json_object(text: str) -> tuple[dict | None, list[str]]:
    return _parse_as_object(strip_special_tokens(text))


def soft_repair_json_object(text: str) -> tuple[dict | None, str | None, list[str]]:
    cleaned = strip_special_tokens(text)
    start = cleaned.find("{")
    if start == -1:
        return None, None, ["No JSON object found in generated text"]
    candidate = cleaned[start:].strip()
    try:
        payload, end_index = json.JSONDecoder().raw_decode(candidate)
    except JSONDecodeError as exc:
        return None, None, [f"JSON decode error: {exc.msg} at position {exc.pos}"]
    if not isinstance(payload, dict):
        return None, None, [f"Top-level JSON value must be an object, got {type(payload).__name__}"]
    return payload, candidate[:end_index], []


def extract_reply(payload: dict | None, raw_text: str) -> str | None:
    if isinstance(payload, dict):
        reply = payload.get("reply")
        if isinstance(reply, str) and reply.strip():
            return reply.strip()
        options = payload.get("options")
        if isinstance(options, list):
            best_index = payload.get("best_option_index")
            if isinstance(best_index, int) and 0 <= best_index < len(options):
                option = options[best_index]
                if isinstance(option, dict):
                    reply = option.get("reply")
                    if isinstance(reply, str) and reply.strip():
                        return reply.strip()
            for option in options:
                if isinstance(option, dict):
                    reply = option.get("reply")
                    if isinstance(reply, str) and reply.strip():
                        return reply.strip()
    match = REPLY_PATTERN.search(raw_text)
    if not match:
        return None
    try:
        return json.loads(f'"{match.group(1)}"')
    except JSONDecodeError:
        return match.group(1)


def _validate_final_payload(payload: dict) -> list[str]:
    return validate_payload_against_schema("final", payload)


def _process_candidate(payload: dict) -> tuple[dict, list[str], list[str]]:
    canonicalized, changes = canonicalize_final_output(payload)
    errors = _validate_final_payload(canonicalized)
    return canonicalized, changes, errors


def _attempt_parse(text: str, stage_label: str) -> tuple[dict | None, list[str], list[dict], str | None]:
    trace: list[dict] = []
    payload, strict_errors = strict_parse_json_object(text)
    trace.append({"stage": f"{stage_label}.strict", "ok": payload is not None, "errors": strict_errors})
    if payload is not None:
        return payload, [], trace, None
    repaired_payload, extracted_json_text, soft_errors = soft_repair_json_object(text)
    trace.append({"stage": f"{stage_label}.soft_repair", "ok": repaired_payload is not None, "errors": soft_errors})
    if repaired_payload is not None:
        return repaired_payload, [], trace, extracted_json_text
    return None, strict_errors + soft_errors, trace, None


def process_runtime_output(
    raw_text: str,
    runtime_defaults: dict | None = None,
    reformatted_text: str | None = None,
) -> dict:
    config = runtime_defaults or load_runtime_defaults()
    parse_flow = config.get("parse_flow", [])
    fallback_payload = dict(config.get("fallback_payload", {"source": "fallback", "reason": "parse_failure"}))

    trace: list[dict] = []
    changes: list[str] = []
    errors: list[str] = []
    extracted_json_text: str | None = None

    payload, parse_errors, parse_trace, extracted_json_text = _attempt_parse(raw_text, "raw")
    trace.extend(parse_trace)
    errors.extend(parse_errors)

    stage_used = "strict" if trace and trace[0]["ok"] else "soft_repair"
    if payload is not None:
        payload, changes, final_errors = _process_candidate(payload)
        trace.append({"stage": "canonicalize_final_output", "ok": not final_errors, "errors": final_errors, "changes": changes})
        if not final_errors:
            return {
                "status": "ok",
                "stage_used": "canonicalize_final_output" if changes else stage_used,
                "payload": payload,
                "changes": changes,
                "errors": [],
                "trace": trace,
                "reformat_attempted": False,
                "reformat_used": False,
                "extracted_json_text": extracted_json_text,
            }
        errors.extend(final_errors)

    reformat_attempted = False
    if "reformat_once" in parse_flow and config.get("max_reformat_retries", 0) > 0:
        reformat_attempted = True
        if reformatted_text:
            reparsed_payload, reparsed_errors, reparsed_trace, reparsed_json_text = _attempt_parse(reformatted_text, "reformat")
            trace.extend(reparsed_trace)
            if reparsed_payload is not None:
                reparsed_payload, reformat_changes, reformat_final_errors = _process_candidate(reparsed_payload)
                trace.append(
                    {
                        "stage": "reformat.canonicalize_final_output",
                        "ok": not reformat_final_errors,
                        "errors": reformat_final_errors,
                        "changes": reformat_changes,
                    }
                )
                if not reformat_final_errors:
                    return {
                        "status": "ok",
                        "stage_used": "reformat_once",
                        "payload": reparsed_payload,
                        "changes": reformat_changes,
                        "errors": [],
                        "trace": trace,
                        "reformat_attempted": True,
                        "reformat_used": True,
                        "extracted_json_text": reparsed_json_text,
                    }
                errors.extend(reparsed_errors + reformat_final_errors)
            else:
                errors.extend(reparsed_errors)
        else:
            trace.append({"stage": "reformat_once", "ok": False, "errors": ["Reformat text was not provided"]})
            errors.append("Reformat text was not provided")

    if "reply_only_fallback" in parse_flow:
        reply = extract_reply(payload, raw_text)
        if not reply and reformatted_text:
            reply = extract_reply(None, reformatted_text)
        if reply:
            return {
                "status": "reply_only_fallback",
                "stage_used": "reply_only_fallback",
                "payload": {
                    "reply": reply,
                    "source": fallback_payload.get("source", "fallback"),
                    "reason": fallback_payload.get("reason", "parse_failure"),
                },
                "changes": changes,
                "errors": errors,
                "trace": trace,
                "reformat_attempted": reformat_attempted,
                "reformat_used": False,
                "extracted_json_text": extracted_json_text,
            }

    return {
        "status": "controlled_error",
        "stage_used": "controlled_error",
        "payload": fallback_payload,
        "changes": changes,
        "errors": errors,
        "trace": trace,
        "reformat_attempted": reformat_attempted,
        "reformat_used": False,
        "extracted_json_text": extracted_json_text,
    }
