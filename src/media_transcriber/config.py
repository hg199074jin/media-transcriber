"""Configuration and machine-bound safety checks."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Literal

import yaml

from .models import DeviceResolution

ORICO_ROOT = Path("/Volumes/ORICO")
DATA_ROOT = ORICO_ROOT / "MediaTranscriber"
CODE_ROOT = ORICO_ROOT / "Projects" / "media-transcriber"
MODEL_NAME = "FunAudioLLM/Fun-ASR-Nano-2512"
SUPPORTED_LANGUAGES = ("中文", "auto", "English", "日文")
SUPPORTED_TIMESTAMPS = ("none", "5m", "10m", "15m")
SUPPORTED_DEVICES = ("auto", "mps", "cpu")


@dataclass(slots=True)
class Settings:
    model_name: str = MODEL_NAME
    model_hub: str = "ms"
    model_revision: str | None = "master"
    vad_model: str = "fsmn-vad"
    vad_revision: str | None = "master"
    language: str = "中文"
    device: Literal["auto", "mps", "cpu"] = "auto"
    itn: bool = True
    output_root: Path = field(default_factory=lambda: DATA_ROOT / "output")
    temp_root: Path = field(default_factory=lambda: DATA_ROOT / "state" / "tmp")
    timestamp: str = "10m"
    paragraph_target_chars: int = 500
    paragraph_max_chars: int = 800
    glossary_default: str | None = None

    def __post_init__(self) -> None:
        if self.model_name != MODEL_NAME:
            raise ValueError(f"only {MODEL_NAME} is supported")
        if self.language not in SUPPORTED_LANGUAGES:
            raise ValueError(f"unsupported language: {self.language}")
        if self.timestamp not in SUPPORTED_TIMESTAMPS:
            raise ValueError(f"unsupported timestamp mode: {self.timestamp}")
        if self.device not in SUPPORTED_DEVICES:
            raise ValueError(f"unsupported device: {self.device}")
        if self.paragraph_target_chars <= 0 or self.paragraph_max_chars < self.paragraph_target_chars:
            raise ValueError("paragraph limits are invalid")

        self.output_root = Path(self.output_root)
        self.temp_root = Path(self.temp_root)

    @classmethod
    def from_file(cls, path: Path | None) -> "Settings":
        if path is None:
            return cls()
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        model = raw.get("model", {})
        vad = raw.get("vad", {})
        output = raw.get("output", {})
        glossary = raw.get("glossary", {})
        return cls(
            model_name=model.get("name", MODEL_NAME),
            model_hub=model.get("hub", "ms"),
            model_revision=model.get("revision"),
            vad_model=vad.get("model", "fsmn-vad"),
            vad_revision=vad.get("revision"),
            language=model.get("language", "中文"),
            device=model.get("device", "auto"),
            itn=bool(model.get("itn", True)),
            output_root=Path(output.get("root", DATA_ROOT / "output")),
            temp_root=Path(output.get("temp_root", DATA_ROOT / "state" / "tmp")),
            timestamp=output.get("timestamp", "10m"),
            paragraph_target_chars=int(output.get("paragraph_target_chars", 500)),
            paragraph_max_chars=int(output.get("paragraph_max_chars", 800)),
            glossary_default=glossary.get("default"),
        )


def resolve_device(requested: str, mps_probe: Callable[[], bool]) -> DeviceResolution:
    if requested not in SUPPORTED_DEVICES:
        raise ValueError(f"unsupported device: {requested}")
    if requested == "cpu":
        return DeviceResolution(requested="cpu", actual="cpu")
    available = bool(mps_probe())
    if requested == "mps" and not available:
        raise RuntimeError("MPS was requested but is unavailable")
    return DeviceResolution(requested=requested, actual="mps" if available else "cpu")
