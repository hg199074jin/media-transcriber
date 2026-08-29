"""Pure transcript-to-Markdown formatting."""

from dataclasses import dataclass
import re

from .models import Segment


@dataclass(frozen=True, slots=True)
class FormatOptions:
    timestamp: str = "10m"
    paragraph_target_chars: int = 500
    paragraph_max_chars: int = 800


def render_markdown(title: str, segments: list[Segment], options: FormatOptions) -> str:
    lines = ["---", f"title: {title}", "source_type: transcript", "---", "", f"# {title}", ""]
    paragraphs = _paragraphs(segments, options)
    last_anchor: int | None = None
    for segment, text in paragraphs:
        anchor = _anchor(segment.start_ms, options.timestamp)
        if anchor is not None and anchor != last_anchor:
            lines.extend([f"## {_format_time(anchor)}", ""])
            last_anchor = anchor
        lines.extend([text, ""])
    return "\n".join(lines).rstrip() + "\n"


def _paragraphs(segments: list[Segment], options: FormatOptions) -> list[tuple[Segment, str]]:
    result: list[tuple[Segment, str]] = []
    buffer: list[str] = []
    anchor: Segment | None = None
    for segment in segments:
        if (
            buffer
            and anchor is not None
            and _anchor(anchor.start_ms, options.timestamp) != _anchor(segment.start_ms, options.timestamp)
        ):
            result.append((anchor, "".join(buffer)))
            buffer, anchor = [], None
        if anchor is None:
            anchor = segment
        buffer.append(_clean_text(segment.text))
        joined = "".join(buffer)
        if len(joined) >= options.paragraph_target_chars and (joined[-1:] in "。！？!?" or len(joined) >= options.paragraph_max_chars):
            result.append((anchor, joined))
            buffer, anchor = [], None
    if buffer and anchor is not None:
        result.append((anchor, "".join(buffer)))
    return result


def _clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    # Only remove an immediately repeated short chunk when it appears three times.
    text = re.sub(r"(.{1,8}?)(\1){2,}", r"\1", text)
    return text


def _anchor(start_ms: int | None, mode: str) -> int | None:
    if start_ms is None or mode == "none":
        return None
    minutes = int(mode[:-1])
    interval_ms = minutes * 60 * 1000
    return (start_ms // interval_ms) * interval_ms


def _format_time(milliseconds: int) -> str:
    total_seconds = milliseconds // 1000
    hours, remainder = divmod(total_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes + hours * 60:02d}:{seconds:02d}"
