from pathlib import Path

from media_transcriber.daemon import process_pending
from media_transcriber.state import JobStore


def test_process_pending_moves_successful_source_to_processed(monkeypatch, tmp_path):
    inbox, processing, processed, failed = (tmp_path / name for name in ("inbox", "processing", "processed", "failed"))
    for path in (inbox, processing, processed, failed):
        path.mkdir()
    source = inbox / "课程.mp4"
    source.write_bytes(b"video")
    store = JobStore(tmp_path / "jobs.sqlite")
    output = tmp_path / "output" / "课程"
    output.mkdir(parents=True)
    (output / "课程.md").write_text("ok", encoding="utf-8")
    (output / "metadata.yaml").write_text("status: success\n", encoding="utf-8")
    monkeypatch.setattr("media_transcriber.daemon.is_stable", lambda path: True)
    monkeypatch.setattr("media_transcriber.daemon.run_transcription", lambda path, settings: type("R", (), {"output_dir": output})())

    process_pending(inbox, processing, processed, failed, store, object())
    assert (processed / source.name).exists()
    assert store.counts()["success"] == 1


def test_process_pending_writes_atomic_error_and_moves_failed_source(monkeypatch, tmp_path):
    inbox, processing, processed, failed = (tmp_path / name for name in ("inbox", "processing", "processed", "failed"))
    for path in (inbox, processing, processed, failed):
        path.mkdir()
    source = inbox / "broken.mp3"
    source.write_bytes(b"video")
    store = JobStore(tmp_path / "jobs.sqlite")
    monkeypatch.setattr("media_transcriber.daemon.is_stable", lambda path: True)
    monkeypatch.setattr("media_transcriber.daemon.run_transcription", lambda path, settings: (_ for _ in ()).throw(RuntimeError("boom")))

    process_pending(inbox, processing, processed, failed, store, object())
    assert (failed / source.name).exists()
    assert (failed / "broken.mp3.error.txt").read_text(encoding="utf-8") == "boom\n"
    assert store.counts()["failed"] == 1
