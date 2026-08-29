from pathlib import Path

import pytest

from media_transcriber.nano import NanoTranscriber


class FakeModel:
    def __init__(self, actual_device="mps"):
        self.kwargs = {"device": actual_device, "hub": "ms", "model_revision": "nano-rev"}
        self.model = type(
            "Model",
            (),
            {"parameters": lambda self: iter((type("Parameter", (), {"device": actual_device})(),))},
        )()
        self.vad_model = type("Vad", (), {"kwargs": {"model_revision": "vad-rev", "hub": "ms"}})()
        self.calls = []

    def generate(self, **kwargs):
        self.calls.append(kwargs)
        return [{"text": "你好，AI。", "timestamp": [[0, 1200]]}]


def test_nano_adapter_passes_language_and_hotwords_to_one_model():
    fake = FakeModel()
    adapter = NanoTranscriber(
        device="mps",
        model_factory=lambda **kwargs: fake,
        mps_probe=lambda: True,
    )
    result = adapter.transcribe(Path("/tmp/course.wav"), "中文", ["Context Engineering"])

    assert result.result[0]["text"] == "你好，AI。"
    assert fake.calls[0]["input"] == "/tmp/course.wav"
    assert fake.calls[0]["language"] == "中文"
    assert fake.calls[0]["hotword"] == "Context Engineering"
    assert adapter.runtime_metadata()["device"]["actual"] == "mps"


def test_nano_adapter_passes_configured_itn_flag_to_model():
    fake = FakeModel()
    adapter = NanoTranscriber(
        device="mps",
        itn=False,
        model_factory=lambda **kwargs: fake,
        mps_probe=lambda: True,
    )

    adapter.transcribe(Path("/tmp/course.wav"), "中文")

    assert fake.calls[0]["use_itn"] is False


def test_strict_mps_rejects_model_that_reports_cpu():
    fake = FakeModel(actual_device="cpu")
    adapter = NanoTranscriber(
        device="mps",
        model_factory=lambda **kwargs: fake,
        mps_probe=lambda: True,
    )
    with pytest.raises(RuntimeError, match="MPS"):
        adapter.load()


def test_strict_mps_rejects_requested_device_when_model_parameters_are_on_cpu():
    fake = FakeModel(actual_device="mps")
    fake.model = type(
        "CpuModel",
        (),
        {"parameters": lambda self: iter((type("Parameter", (), {"device": "cpu"})(),))},
    )()
    adapter = NanoTranscriber(
        device="mps",
        model_factory=lambda **kwargs: fake,
        mps_probe=lambda: True,
    )

    with pytest.raises(RuntimeError, match="MPS"):
        adapter.load()


def test_strict_mps_rejects_fallback_that_happens_during_inference():
    fake = FakeModel(actual_device="mps")

    def fallback_to_cpu(**kwargs):
        fake.calls.append(kwargs)
        fake.model = type(
            "CpuModel",
            (),
            {"parameters": lambda self: iter((type("Parameter", (), {"device": "cpu"})(),))},
        )()
        return [{"text": "你好", "timestamp": [[0, 100]]}]

    fake.generate = fallback_to_cpu
    adapter = NanoTranscriber(
        device="mps",
        model_factory=lambda **kwargs: fake,
        mps_probe=lambda: True,
    )

    with pytest.raises(RuntimeError, match="MPS"):
        adapter.transcribe(Path("/tmp/course.wav"), "中文")


def test_auto_records_unknown_when_model_device_cannot_be_verified():
    fake = FakeModel(actual_device="mps")
    fake.model = object()
    adapter = NanoTranscriber(
        device="auto",
        model_factory=lambda **kwargs: fake,
        mps_probe=lambda: True,
    )

    adapter.load()

    assert adapter.runtime_metadata()["device"]["actual"] == "unknown"
