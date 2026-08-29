"""Input media validation and ffprobe integration."""

import json
import subprocess
from pathlib import Path

from .models import MediaInfo

FFPROBE = "/opt/homebrew/bin/ffprobe"
SUPPORTED_EXTENSIONS = {
    ".mp4", ".mov", ".mkv", ".avi", ".mp3", ".m4a", ".wav", ".flac", ".aac"
}


def probe_media(path: Path) -> MediaInfo:
    path = Path(path)
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"unsupported media type: {path.suffix or '<none>'}")
    if not path.is_file():
        raise FileNotFoundError(path)
    completed = subprocess.run(
        [
            FFPROBE,
            "-v",
            "error",
            "-show_entries",
            "format=duration,format_name,size",
            "-of",
            "json",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    fmt = json.loads(completed.stdout).get("format", {})
    duration = float(fmt.get("duration", 0.0))
    size = int(fmt.get("size", path.stat().st_size))
    media_type = "video" if path.suffix.lower() in {".mp4", ".mov", ".mkv", ".avi"} else "audio"
    return MediaInfo(path=path, duration_seconds=duration, size_bytes=size, media_type=media_type)
