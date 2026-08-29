from pathlib import Path

from media_transcriber.watcher import is_stable, claim_to_processing


def test_stability_requires_unchanged_size_and_mtime_for_window():
    path = Path("/tmp/course.mp4")
    samples = iter([(10, 1.0), (10, 1.0), (10, 1.0), (10, 1.0)])
    assert is_stable(path, stable_seconds=15, sample_interval=5, stat=lambda _: next(samples), sleeper=lambda _: None)


def test_claim_to_processing_uses_same_volume_atomic_move(tmp_path):
    inbox = tmp_path / "inbox"
    processing = tmp_path / "processing"
    inbox.mkdir()
    processing.mkdir()
    source = inbox / "课程.mp4"
    source.write_bytes(b"video")
    destination = claim_to_processing(source, processing)
    assert destination == processing / source.name
    assert destination.read_bytes() == b"video"
    assert not source.exists()
