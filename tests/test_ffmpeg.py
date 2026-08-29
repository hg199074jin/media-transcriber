from pathlib import Path

from media_transcriber.ffmpeg import extract_audio


def test_extract_audio_uses_absolute_ffmpeg_and_writes_16k_mono(monkeypatch, tmp_path):
    source = tmp_path / "课程 name.m4a"
    source.write_bytes(b"source")
    temp_root = tmp_path / "state" / "tmp"
    monkeypatch.setattr("media_transcriber.ffmpeg.ORICO_ROOT", tmp_path)
    calls = []

    def fake_run(args, **kwargs):
        calls.append((args, kwargs))
        Path(args[-1]).parent.mkdir(parents=True, exist_ok=True)
        Path(args[-1]).write_bytes(b"wav")
        return type("Completed", (), {"stdout": "", "stderr": ""})()

    monkeypatch.setattr("media_transcriber.ffmpeg.subprocess.run", fake_run)
    artifact = extract_audio(source, temp_root)

    args, kwargs = calls[0]
    assert args[0].endswith("ffmpeg")
    assert "-ac" in args and args[args.index("-ac") + 1] == "1"
    assert "-ar" in args and args[args.index("-ar") + 1] == "16000"
    assert artifact.path.exists()
    assert artifact.path.parent == temp_root
    assert source.read_bytes() == b"source"
