from pathlib import Path

from media_transcriber import watcher
from media_transcriber.watcher import claim_to_processing, is_stable, move_to_directory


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


def test_archiving_collision_allocates_a_new_name_without_overwriting_original(tmp_path):
    inbox = tmp_path / "inbox"
    processed = tmp_path / "processed"
    inbox.mkdir()
    processed.mkdir()
    source = inbox / "课程.mp4"
    source.write_bytes(b"new original")
    (processed / "课程.mp4").write_bytes(b"existing original")

    destination = move_to_directory(source, processed)

    assert destination.name == "课程 (1).mp4"
    assert destination.read_bytes() == b"new original"
    assert (processed / "课程.mp4").read_bytes() == b"existing original"


def test_atomic_archive_retries_when_a_target_appears_after_name_selection(monkeypatch, tmp_path):
    inbox = tmp_path / "inbox"
    processed = tmp_path / "processed"
    inbox.mkdir()
    processed.mkdir()
    source = inbox / "课程.mp4"
    source.write_bytes(b"new original")
    real_move = watcher._rename_no_replace
    calls = 0

    def collide_once(source_path, target):
        nonlocal calls
        calls += 1
        if calls == 1:
            target.write_bytes(b"concurrent original")
            raise FileExistsError(target)
        real_move(source_path, target)

    monkeypatch.setattr(watcher, "_rename_no_replace", collide_once)

    destination = move_to_directory(source, processed)

    assert destination.name == "课程 (1).mp4"
    assert (processed / "课程.mp4").read_bytes() == b"concurrent original"
    assert destination.read_bytes() == b"new original"
