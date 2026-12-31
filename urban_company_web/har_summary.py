"""Create a value-free summary of a browser HAR file."""

from __future__ import annotations

import argparse
import base64
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, unquote, urlsplit


_EMAIL = re.compile(r"^[^/@\s]+@[^/@\s]+\.[^/@\s]+$")
_PHONE = re.compile(r"^\+?[0-9][0-9 .()-]{5,}$")
_UUID = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
    r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_LONG_HEX = re.compile(r"^[0-9a-fA-F]{16,}$")


def _looks_private(value: str) -> bool:
    decoded = unquote(value)
    return bool(
        _EMAIL.fullmatch(decoded)
        or _PHONE.fullmatch(decoded)
        or _UUID.fullmatch(decoded)
        or _LONG_HEX.fullmatch(decoded)
    )


def _safe_path(path: str) -> str:
    parts = path.split("/")
    return "/".join(":id" if _looks_private(part) else part for part in parts)


def _safe_key(key: Any) -> str:
    name = str(key)
    return "[dynamic_key]" if _looks_private(name) else name


def _shape(value: Any, depth: int = 0) -> Any:
    """Return only JSON keys and value types, never the values themselves."""
    if depth >= 8:
        return "nested"
    if isinstance(value, dict):
        return {_safe_key(key): _shape(child, depth + 1) for key, child in value.items()}
    if isinstance(value, list):
        return {"type": "array", "items": _shape(value[0], depth + 1) if value else "empty"}
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    return "other"


def _decode_text(body: dict[str, Any]) -> str | None:
    text = body.get("text")
    if not isinstance(text, str):
        return None
    if body.get("encoding") == "base64":
        try:
            return base64.b64decode(text, validate=True).decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            return None
    return text


def _body_shape(body: Any, mime_type: str = "") -> Any:
    if not isinstance(body, dict):
        return None
    text = _decode_text(body)
    if text is None:
        return None

    try:
        return _shape(json.loads(text))
    except (json.JSONDecodeError, TypeError):
        pass

    if "application/x-www-form-urlencoded" in mime_type.lower():
        return {key: "string" for key, _ in parse_qsl(text, keep_blank_values=True)}
    return {"type": "non_json", "mime_type": mime_type or "unknown"}


def _header_names(headers: Any) -> list[str]:
    if not isinstance(headers, list):
        return []
    names = {
        item["name"].lower()
        for item in headers
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }
    return sorted(names)


def summarize_entry(entry: dict[str, Any]) -> dict[str, Any] | None:
    request = entry.get("request")
    response = entry.get("response")
    if not isinstance(request, dict) or not isinstance(response, dict):
        return None

    parsed_url = urlsplit(request.get("url", ""))
    if parsed_url.scheme not in {"http", "https"} or not parsed_url.hostname:
        return None

    post_data = request.get("postData")
    request_mime = post_data.get("mimeType", "") if isinstance(post_data, dict) else ""
    content = response.get("content")
    response_mime = content.get("mimeType", "") if isinstance(content, dict) else ""

    return {
        "method": request.get("method", "unknown"),
        "host": parsed_url.hostname,
        "path": _safe_path(parsed_url.path),
        "query_names": sorted({key for key, _ in parse_qsl(parsed_url.query)}),
        "request_header_names": _header_names(request.get("headers")),
        "request_fields": _body_shape(post_data, request_mime),
        "status": response.get("status"),
        "response_mime_type": response_mime or "unknown",
        "response_header_names": _header_names(response.get("headers")),
        "response_fields": _body_shape(content, response_mime),
    }


def summarize_har(document: dict[str, Any]) -> dict[str, Any]:
    log = document.get("log")
    entries = log.get("entries") if isinstance(log, dict) else None
    if not isinstance(entries, list):
        raise ValueError("The file does not contain a HAR log.entries list")
    summary = [item for entry in entries if isinstance(entry, dict)
               if (item := summarize_entry(entry)) is not None]
    return {"entry_count": len(summary), "entries": summary}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("har_file", type=Path, help="Local HAR file; it is not uploaded")
    parser.add_argument("--output", type=Path, help="Write the value-free summary to this path")
    args = parser.parse_args()

    with args.har_file.open("r", encoding="utf-8") as handle:
        summary = summarize_har(json.load(handle))
    if not summary["entries"]:
        print(
            "No HTTP requests were captured. Open DevTools > Network before "
            "reloading the page, then confirm the request table has rows before export.",
            file=sys.stderr,
        )
        return 2
    rendered = json.dumps(summary, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.write_text(rendered, encoding="utf-8")
        print(f"Wrote value-free request summary to {args.output}")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
