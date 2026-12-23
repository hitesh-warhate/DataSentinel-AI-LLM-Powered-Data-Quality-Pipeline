"""
utils/json_parser.py
--------------------
Robust JSON extraction helper for LLM text responses.
"""
from __future__ import annotations

import json
import re


def extract_json_from_response(response: str) -> dict | None:
    """
    Robustly extract the first valid JSON object from an LLM response, handling:
    - Plain JSON responses
    - Markdown fenced code blocks (```json { ... } ```)
    - Extra prose before or after the JSON payload
    Returns the parsed dict, or None if no valid JSON object is found.
    """
    if not response:
        return None

    text = response.strip()
    if not text:
        return None

    # Strategy 1: parse the full response directly
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        pass

    # Strategy 2: extract from markdown fenced code blocks
    for pattern in (
        r"```(?:json)?\s*(\{[\s\S]*?\})\s*```",
        r"```(?:json)?\s*([\s\S]*?)\s*```",
    ):
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            try:
                parsed = json.loads(match.group(1))
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                continue

    # Strategy 3: scan character-by-character for the first balanced JSON object
    brace_count = 0
    in_string = False
    escape_next = False
    json_start = -1

    for i, char in enumerate(text):
        if escape_next:
            escape_next = False
            continue

        if char == "\\":
            if in_string:
                escape_next = True
            continue

        if char == '"':
            in_string = not in_string
            continue

        if in_string:
            continue

        if char == "{":
            if brace_count == 0:
                json_start = i
            brace_count += 1
        elif char == "}" and brace_count > 0:
            brace_count -= 1
            if brace_count == 0 and json_start >= 0:
                candidate = text[json_start : i + 1]
                try:
                    parsed = json.loads(candidate)
                    if isinstance(parsed, dict):
                        return parsed
                except json.JSONDecodeError:
                    json_start = -1

    return None
