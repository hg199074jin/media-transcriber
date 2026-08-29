"""Metadata schema and YAML serialization."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from .config import MODEL_NAME


def build_metadata(
    *,
    title: str,
    source_filename: str,
    source_type: str,
    duration_seconds: float,
    size_bytes: int,
    language: str,
    itn: bool,
    device: dict[str, str],
    runtime: dict[str, Any],
    glossary_name: str | None,
    glossary_count: int,
    timestamp_mode: str = "10m",
    status: str = "success",
) -> dict[str, Any]:
    interval = None if timestamp_mode == "none" else int(timestamp_mode[:-1])
    return {
        "schema_version": 1,
        "title": title,
        "source": {
            "filename": source_filename,
            "type": source_type,
            "duration_seconds": duration_seconds,
            "size_bytes": size_bytes,
        },
        "transcription": {"model": MODEL_NAME, "language": language, "itn": itn},
        "vad": {"model": "fsmn-vad", "max_single_segment_time_ms": 30000},
        "device": device,
        "runtime": runtime,
        "timestamps": {"mode": "sparse" if interval else "none", "interval_minutes": interval, "source": "vad"},
        "hotwords": {"glossary": glossary_name, "count": glossary_count},
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
    }


def dump_metadata(path: Path, metadata: dict[str, Any]) -> None:
    path.write_text(yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False), encoding="utf-8")
