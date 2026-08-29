from pathlib import Path

import pytest

from media_transcriber.config import Settings
from media_transcriber.models import RawTranscription
from media_transcriber.pipeline import run_transcription


class FakeTranscriber:
    def __init__(self):
        self.loaded = False

    def transcribe(self, audio_path, language, hotwords):
        self.loaded = True
        return RawTranscription([{"text": "这是课程正文。", "timestamp": [[0, 1000]]}])

    def runtime_metadata(self):
        return {"device": {"requested": "auto", "actual": "cpu"}, "model_revision": "rev"}


def _settings(tmp_path):
    data = tmp_path / "data"
    return Settings(output_root=data / "output", temp_root=data / "state" / "tmp")


def test_pipeline_publishes_markdown_and_metadata_without_mutating_source(monkeypatch, tmp_path):
    source = tmp_path / "中文 课程.mp4"
    source.write_bytes(b"original")
    monkeypatch.setattr("media_transcriber.pipeline.probe_media", lambda path: type("Info", (), {
        "duration_seconds": 12.0, "size_bytes": 8, "media_type": "video"
    })())
    monkeypatch.setattr("media_transcriber.pipeline.extract_audio", lambda source, temp_root: type("A", (), {"path": temp_root / "audio.wav"})())
    Path(_settings(tmp_path).temp_root).mkdir(parents=True)
    Path(_settings(tmp_path).temp_root / "audio.wav").write_bytes(b"wav")

    result = run_transcription(source, _settings(tmp_path), transcriber=FakeTranscriber())
    assert result.markdown_path.exists()
    assert result.metadata_path.exists()
    assert "这是课程正文" in result.markdown_path.read_text(encoding="utf-8")
    assert source.read_bytes() == b"original"


def test_pipeline_refuses_existing_output_unless_force(monkeypatch, tmp_path):
    source = tmp_path / "course.mp3"
    source.write_bytes(b"source")
    settings = _settings(tmp_path)
    output = settings.output_root / source.stem
    output.mkdir(parents=True)
    with pytest.raises(FileExistsError):
        run_transcription(source, settings, transcriber=FakeTranscriber())


def test_force_replaces_only_markdown_and_metadata(monkeypatch, tmp_path):
    source = tmp_path / "course.m4a"
    source.write_bytes(b"source")
    settings = _settings(tmp_path)
    output = settings.output_root / source.stem
    output.mkdir(parents=True)
    (output / "course.md").write_text("old", encoding="utf-8")
    (output / "metadata.yaml").write_text("old", encoding="utf-8")
    (output / "unmanaged.txt").write_text("keep", encoding="utf-8")
    monkeypatch.setattr("media_transcriber.pipeline.probe_media", lambda path: type("Info", (), {
        "duration_seconds": 1.0, "size_bytes": 6, "media_type": "audio"
    })())
    monkeypatch.setattr("media_transcriber.pipeline.extract_audio", lambda source, temp_root: type("A", (), {"path": temp_root / "audio.wav"})())
    Path(settings.temp_root).mkdir(parents=True)
    (settings.temp_root / "audio.wav").write_bytes(b"wav")
    run_transcription(source, settings, transcriber=FakeTranscriber(), force=True)
    assert "这是课程正文" in (output / "course.md").read_text(encoding="utf-8")
    assert (output / "unmanaged.txt").read_text(encoding="utf-8") == "keep"
