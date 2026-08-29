"""Normalize FunASR's version-sensitive result shapes."""

import re
from collections.abc import Iterable

from .models import Segment

_CONTROL_TAG = re.compile(r"<\|[^>]+\|>")


def normalize_result(raw: object) -> list[Segment]:
    items: Iterable[object]
    if isinstance(raw, dict):
        items = raw.get("sentences") or raw.get("segments") or [raw]
    elif isinstance(raw, list | tuple):
        items = raw
    else:
        items = [{"text": str(raw)}]

    segments: list[Segment] = []
    for item in items:
        if isinstance(item, str):
            text = item
            start_ms = end_ms = None
        elif isinstance(item, dict):
            text = str(item.get("text") or item.get("sentence") or "")
            start_ms, end_ms = _times(item)
        else:
            continue
        text = _CONTROL_TAG.sub("", text).strip()
        if text:
            segments.append(Segment(start_ms, end_ms, text))
    return segments


def _times(item: dict) -> tuple[int | None, int | None]:
    if item.get("start") is not None or item.get("end") is not None:
        return _to_ms(item.get("start")), _to_ms(item.get("end"))
    timestamp = item.get("timestamp") or item.get("timestamps")
    if isinstance(timestamp, list) and timestamp:
        first = timestamp[0]
        if isinstance(first, (list, tuple)) and len(first) >= 2:
            return _to_ms(first[0]), _to_ms(first[1])
        if isinstance(first, dict):
            return _to_ms(first.get("start_time")), _to_ms(first.get("end_time"))
    return None, None


def _to_ms(value: object) -> int | None:
    if value is None:
        return None
    number = float(value)
    return int(round(number * 1000)) if isinstance(value, float) and number < 10000 else int(round(number))
