"""Controlled FFmpeg extraction to ORICO temporary storage."""

import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path

FFMPEG = "/opt/homebrew/bin/ffmpeg"
ORICO_ROOT = Path("/Volumes/ORICO")


@dataclass(frozen=True, slots=True)
class AudioArtifact:
    path: Path


def extract_audio(source: Path, temp_root: Path) -> AudioArtifact:
    source = Path(source)
    temp_root = Path(temp_root)
    if not source.is_file():
        raise FileNotFoundError(source)
    if not temp_root.is_absolute() or ORICO_ROOT not in temp_root.parents:
        raise ValueError("temporary audio must be stored under /Volumes/ORICO")
    temp_root.mkdir(parents=True, exist_ok=True)
    target = temp_root / f"{source.stem}.{uuid.uuid4().hex}.wav"
    subprocess.run(
        [
            FFMPEG,
            "-nostdin",
            "-y",
            "-v",
            "error",
            "-i",
            str(source),
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            str(target),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return AudioArtifact(path=target)
