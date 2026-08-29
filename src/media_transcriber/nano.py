"""Fun-ASR-Nano adapter; no alternate ASR backend is supported."""

from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any, Callable

from .config import MODEL_NAME, resolve_device
from .models import DeviceResolution, RawTranscription


def _mps_available() -> bool:
    try:
        import torch

        return bool(torch.backends.mps.is_available())
    except (ImportError, AttributeError):
        return False


def _default_factory(**kwargs: Any) -> Any:
    from funasr import AutoModel

    return AutoModel(**kwargs)


class NanoTranscriber:
    def __init__(
        self,
        device: str = "auto",
        itn: bool = True,
        model_revision: str | None = None,
        vad_revision: str | None = None,
        model_factory: Callable[..., Any] | None = None,
        mps_probe: Callable[[], bool] | None = None,
    ) -> None:
        self.requested_device = device
        self.itn = itn
        self.model_revision = model_revision
        self.vad_revision = vad_revision
        self._factory = model_factory or _default_factory
        self._mps_probe = mps_probe or _mps_available
        self.device_resolution: DeviceResolution | None = None
        self.model: Any | None = None

    def load(self) -> "NanoTranscriber":
        self.device_resolution = resolve_device(self.requested_device, self._mps_probe)
        kwargs: dict[str, Any] = {
            "model": MODEL_NAME,
            "trust_remote_code": True,
            "vad_model": "fsmn-vad",
            "vad_kwargs": {"max_single_segment_time": 30000},
            "device": self.device_resolution.actual,
            "hub": "ms",
        }
        if self.model_revision:
            kwargs["model_revision"] = self.model_revision
        if self.vad_revision:
            kwargs["vad_model_revision"] = self.vad_revision
        self.model = self._factory(**kwargs)
        self._verify_actual_device("model load")
        return self

    @staticmethod
    def _reported_device(model: Any) -> str | None:
        inner = getattr(model, "model", None)
        for candidate in (inner, model):
            if candidate is None:
                continue
            reported = NanoTranscriber._device_name(getattr(candidate, "device", None))
            if reported:
                return reported
            parameters = getattr(candidate, "parameters", None)
            if callable(parameters):
                try:
                    first_parameter = next(parameters())
                except (StopIteration, TypeError):
                    continue
                reported = NanoTranscriber._device_name(getattr(first_parameter, "device", None))
                if reported:
                    return reported
        return None

    @staticmethod
    def _device_name(device: Any) -> str | None:
        value = str(device) if device is not None else ""
        if value.startswith("mps"):
            return "mps"
        if value.startswith("cpu"):
            return "cpu"
        return None

    def transcribe(
        self,
        audio_path: Path,
        language: str = "中文",
        hotwords: list[str] | None = None,
    ) -> RawTranscription:
        if self.model is None:
            self.load()
        assert self.model is not None
        words = " ".join(w.strip() for w in (hotwords or []) if w.strip())
        cfg: dict[str, Any] = {
            "input": str(audio_path),
            "language": language,
            "use_itn": self.itn,
        }
        if words:
            cfg["hotword"] = words
        result = self.model.generate(**cfg)
        self._verify_actual_device("inference")
        return RawTranscription(result=result)

    def _verify_actual_device(self, phase: str) -> None:
        assert self.model is not None
        actual = self._reported_device(self.model)
        if actual:
            self.device_resolution = DeviceResolution(
                requested=self.requested_device,
                actual=actual,
            )
        else:
            self.device_resolution = DeviceResolution(
                requested=self.requested_device,
                actual="unknown",
            )
        if self.requested_device == "mps" and actual != "mps":
            reported = actual or "unverified"
            raise RuntimeError(f"MPS was requested but {phase} used {reported}")

    def runtime_metadata(self) -> dict[str, object]:
        resolution = self.device_resolution or DeviceResolution(
            requested=self.requested_device,
            actual="unknown",
        )
        model_kwargs = getattr(self.model, "kwargs", {}) or {}
        vad = getattr(self.model, "vad_model", None)
        vad_kwargs = getattr(vad, "kwargs", {}) or {}
        return {
            "device": {"requested": resolution.requested, "actual": resolution.actual},
            "model": MODEL_NAME,
            "hub": model_kwargs.get("hub", "ms"),
            "model_revision": model_kwargs.get("model_revision", self.model_revision),
            "vad_model": "fsmn-vad",
            "vad_model_revision": vad_kwargs.get("model_revision", self.vad_revision),
            "cache_paths": {
                "nano": _existing_cache(
                    "/Users/sandro/.cache/modelscope/models/FunAudioLLM--Fun-ASR-Nano-2512/snapshots/master"
                ),
                "vad": _existing_cache(
                    "/Users/sandro/.cache/modelscope/models/iic--speech_fsmn_vad_zh-cn-16k-common-pytorch/snapshots/master"
                ),
            },
            "packages": {
                name: _package_version(name)
                for name in (
                    "python",
                    "torch",
                    "torchaudio",
                    "funasr",
                    "modelscope",
                    "tiktoken",
                    "huggingface-hub",
                )
            },
        }


def _package_version(name: str) -> str:
    if name == "python":
        import platform

        return platform.python_version()
    try:
        return version(name)
    except PackageNotFoundError:
        return "unavailable"


def _existing_cache(path: str) -> str | None:
    return path if Path(path).is_dir() else None
