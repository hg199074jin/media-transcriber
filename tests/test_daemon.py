from pathlib import Path

import pytest

from media_transcriber.config import Settings
from media_transcriber.daemon import _validate_watcher_settings, _watcher_lock, process_pending, requeue_failed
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


def test_requeue_failed_moves_media_back_to_inbox_and_updates_its_path(tmp_path):
    inbox, failed = tmp_path / "inbox", tmp_path / "failed"
    inbox.mkdir()
    failed.mkdir()
    source = failed / "broken.mp3"
    source.write_bytes(b"original")
    store = JobStore(tmp_path / "jobs.sqlite")
    job_id = store.create_job(source.name, source, 8, 1.0)
    store.set_status(job_id, "failed", error="boom")

    assert requeue_failed(store, inbox, job_id) == 1
    job = store.get(job_id)
    assert job.status == "pending"
    assert job.source_path == inbox / source.name
    assert job.source_path.read_bytes() == b"original"


def test_watcher_lock_allows_only_one_daemon_owner(tmp_path):
    lock_path = tmp_path / "state" / "watcher.lock"

    with _watcher_lock(lock_path) as first_owner:
        with _watcher_lock(lock_path) as second_owner:
            assert first_owner is True
            assert second_owner is False


def test_watcher_refuses_roots_outside_orico_before_recovery(tmp_path):
    settings = Settings(output_root=tmp_path / "outside", temp_root=tmp_path / "temp")

    with pytest.raises(ValueError, match="inside /Volumes/ORICO"):
        _validate_watcher_settings(settings)
