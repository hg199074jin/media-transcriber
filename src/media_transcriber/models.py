"""Small domain models shared by the pipeline and formatter."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Segment:
    """A normalized piece of transcript with optional audio boundaries."""

    start_ms: int | None
    end_ms: int | None
    text: str

    def __post_init__(self) -> None:
        if not self.text or not self.text.strip():
            raise ValueError("segment text must not be empty")
        if self.start_ms is not None and self.start_ms < 0:
            raise ValueError("segment start_ms must be non-negative")
        if self.end_ms is not None and self.end_ms < 0:
            raise ValueError("segment end_ms must be non-negative")
        if (
            self.start_ms is not None
            and self.end_ms is not None
            and self.end_ms < self.start_ms
        ):
            raise ValueError("segment end_ms must be >= start_ms")

    @property
    def duration_ms(self) -> int | None:
        if self.start_ms is None or self.end_ms is None:
            return None
        return self.end_ms - self.start_ms


@dataclass(frozen=True, slots=True)
class DeviceResolution:
    requested: str
    actual: str


@dataclass(frozen=True, slots=True)
class MediaInfo:
    path: Path
    duration_seconds: float
    size_bytes: int
    media_type: str


@dataclass(frozen=True, slots=True)
class RawTranscription:
    result: object
    duration_seconds: float | None = None
