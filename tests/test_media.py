from pathlib import Path

import pytest

from media_transcriber.media import SUPPORTED_EXTENSIONS, probe_media


def test_probe_media_parses_duration_and_type(monkeypatch, tmp_path):
    source = tmp_path / "中文 课程.mp4"
    source.write_bytes(b"source")

    def fake_run(args, **kwargs):
        assert args[0].endswith("ffprobe")
        assert str(source) in args
        return type("Completed", (), {"stdout": '{"format":{"duration":"12.5","format_name":"mov,mp4,m4a,3gp,3g2,mj2","size":"6"}}'})()

    monkeypatch.setattr("media_transcriber.media.subprocess.run", fake_run)
    info = probe_media(source)
    assert info.duration_seconds == 12.5
    assert info.size_bytes == 6
    assert info.media_type == "video"


def test_probe_media_rejects_unsupported_or_missing_source(tmp_path):
    with pytest.raises(ValueError, match="unsupported"):
        probe_media(tmp_path / "notes.txt")
    with pytest.raises(FileNotFoundError):
        probe_media(tmp_path / "missing.mp4")


def test_supported_media_extensions_are_exact():
    assert SUPPORTED_EXTENSIONS == {
        ".mp4", ".mov", ".mkv", ".avi", ".mp3", ".m4a", ".wav", ".flac", ".aac"
    }
