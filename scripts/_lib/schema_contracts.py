from __future__ import annotations

import json
from pathlib import Path

from _lib.contracts import canonicalize_final_output
from _lib.files import REPO_ROOT, read_json


SCHEMA_PATHS = {
    "input": REPO_ROOT / "configs" / "schemas" / "inference_input.schema.json",
    "pass1": REPO_ROOT / "configs" / "schemas" / "pass_1_output.schema.json",
    "pass2": REPO_ROOT / "configs" / "schemas" / "pass_2_output.schema.json",
    "final": REPO_ROOT / "configs" / "schemas" / "final_output.schema.json",
}


def _schema_type_name(value) -> str:
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    if value is None:
        return "null"
    return type(value).__name__


def _matches_type(value, expected_type: str) -> bool:
    if expected_type == "object":
        return isinstance(value, dict)
    if expected_type == "array":
        return isinstance(value, list)
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected_type == "boolean":
        return isinstance(value, bool)
    return False


def _validate_schema_node(value, schema: dict, path: str, errors: list[str]) -> None:
    expected_type = schema.get("type")
    if expected_type and not _matches_type(value, expected_type):
        errors.append(f"{path}: expected {expected_type}, got {_schema_type_name(value)}")
        return

    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: value must equal {schema['const']!r}")

    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: value must be one of {schema['enum']}")

    if expected_type == "string":
        min_length = schema.get("minLength")
        if min_length is not None and len(value) < min_length:
            errors.append(f"{path}: string is shorter than minLength {min_length}")
        return

    if expected_type in {"integer", "number"}:
        minimum = schema.get("minimum")
        maximum = schema.get("maximum")
        if minimum is not None and value < minimum:
            errors.append(f"{path}: value is smaller than minimum {minimum}")
        if maximum is not None and value > maximum:
            errors.append(f"{path}: value is larger than maximum {maximum}")
        return

    if expected_type == "array":
        min_items = schema.get("minItems")
        max_items = schema.get("maxItems")
        if min_items is not None and len(value) < min_items:
            errors.append(f"{path}: array has fewer than minItems {min_items}")
        if max_items is not None and len(value) > max_items:
            errors.append(f"{path}: array has more than maxItems {max_items}")
        if schema.get("uniqueItems"):
            seen = set()
            for item in value:
                marker = json.dumps(item, sort_keys=True, ensure_ascii=False)
                if marker in seen:
                    errors.append(f"{path}: array items must be unique")
                    break
                seen.add(marker)
        item_schema = schema.get("items")
        if item_schema:
            for index, item in enumerate(value):
                _validate_schema_node(item, item_schema, f"{path}.{index}", errors)
        return

    if expected_type == "object":
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        for key in required:
            if key not in value:
                errors.append(f"{path}.{key}: missing required property")
        if schema.get("additionalProperties") is False:
            allowed = set(properties.keys())
            for key in value.keys():
                if key not in allowed:
                    errors.append(f"{path}.{key}: additional property is not allowed")
        for key, child_schema in properties.items():
            if key in value:
                _validate_schema_node(value[key], child_schema, f"{path}.{key}", errors)


def validate_payload_against_schema(kind: str, payload: dict) -> list[str]:
    schema = read_json(SCHEMA_PATHS[kind])
    errors: list[str] = []
    _validate_schema_node(payload, schema, "<root>", errors)
    return errors


def validate_payload_runtime(kind: str, payload: dict) -> tuple[dict, list[str], list[str]]:
    candidate = payload
    changes: list[str] = []
    if kind == "final":
        candidate, changes = canonicalize_final_output(payload)
    errors = validate_payload_against_schema(kind, candidate)
    return candidate, changes, errors
