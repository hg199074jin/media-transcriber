from media_transcriber.daemon import recover_jobs
from media_transcriber.state import JobStore


def test_recovery_marks_success_only_after_archiving_published_source(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite")
    inbox, processing, processed, failed = (tmp_path / name for name in ("inbox", "processing", "processed", "failed"))
    for path in (inbox, processing, processed, failed):
        path.mkdir()
    source = processing / "课程.mp4"
    source.write_bytes(b"video")
    stat = source.stat()
    job_id = store.create_job("课程.mp4", source, stat.st_size, stat.st_mtime)
    store.claim_pending()
    output = tmp_path / "output" / "课程"
    output.mkdir(parents=True)
    (output / "课程.md").write_text("ok", encoding="utf-8")
    (output / "metadata.yaml").write_text("status: success\n", encoding="utf-8")
    recover_jobs(store, inbox, processing, processed, failed, tmp_path / "output")
    assert store.get(job_id).status == "success"
    assert (processed / source.name).is_file()


def test_recovery_requeues_interrupted_processing_media_without_published_success(tmp_path):
    inbox, processing, processed, failed = (tmp_path / name for name in ("inbox", "processing", "processed", "failed"))
    for path in (inbox, processing, processed, failed):
        path.mkdir()
    source = processing / "课程.mp4"
    source.write_bytes(b"original")
    store = JobStore(tmp_path / "jobs.sqlite")
    stat = source.stat()
    job_id = store.create_job(source.name, source, stat.st_size, stat.st_mtime)
    store.claim_pending()

    recover_jobs(store, inbox, processing, processed, failed, tmp_path / "output")

    job = store.get(job_id)
    assert job.status == "pending"
    assert job.source_path == inbox / source.name
    assert job.source_path.read_bytes() == b"original"


def test_recovery_finishes_archival_after_success_outputs_were_published(tmp_path):
    inbox, processing, processed, failed = (tmp_path / name for name in ("inbox", "processing", "processed", "failed"))
    for path in (inbox, processing, processed, failed):
        path.mkdir()
    source = processing / "课程.mp4"
    source.write_bytes(b"original")
    store = JobStore(tmp_path / "jobs.sqlite")
    stat = source.stat()
    job_id = store.create_job(source.name, source, stat.st_size, stat.st_mtime)
    store.claim_pending()
    output = tmp_path / "output" / "课程"
    output.mkdir(parents=True)
    (output / "课程.md").write_text("ok", encoding="utf-8")
    (output / "metadata.yaml").write_text("status: success\n", encoding="utf-8")

    recover_jobs(store, inbox, processing, processed, failed, tmp_path / "output")

    assert store.get(job_id).status == "success"
    assert (processed / source.name).read_bytes() == b"original"


def test_recovery_uses_persisted_collision_resolved_processing_path(tmp_path):
    inbox, processing, processed, failed = (tmp_path / name for name in ("inbox", "processing", "processed", "failed"))
    for path in (inbox, processing, processed, failed):
        path.mkdir()
    unrelated = processing / "课程.mp4"
    unrelated.write_bytes(b"unrelated")
    interrupted = processing / "课程 (1).mp4"
    interrupted.write_bytes(b"original")
    store = JobStore(tmp_path / "jobs.sqlite")
    stat = interrupted.stat()
    job_id = store.create_job("课程.mp4", interrupted, stat.st_size, stat.st_mtime)
    store.claim_pending()

    recover_jobs(store, inbox, processing, processed, failed, tmp_path / "output")

    assert (inbox / "课程 (1).mp4").read_bytes() == b"original"
    assert unrelated.read_bytes() == b"unrelated"


def test_recovery_uses_collision_resolved_name_for_published_output(tmp_path):
    inbox, processing, processed, failed = (tmp_path / name for name in ("inbox", "processing", "processed", "failed"))
    for path in (inbox, processing, processed, failed):
        path.mkdir()
    source = processing / "课程 (1).mp4"
    source.write_bytes(b"original")
    stat = source.stat()
    store = JobStore(tmp_path / "jobs.sqlite")
    job_id = store.create_job("课程.mp4", source, stat.st_size, stat.st_mtime)
    store.claim_pending()
    output = tmp_path / "output" / "课程 (1)"
    output.mkdir(parents=True)
    (output / "课程 (1).md").write_text("ok", encoding="utf-8")
    (output / "metadata.yaml").write_text("status: success\n", encoding="utf-8")

    recover_jobs(store, inbox, processing, processed, failed, tmp_path / "output")

    assert store.get(job_id).status == "success"
    assert (processed / source.name).is_file()


def test_recovery_ignores_mismatched_stale_collision_candidate(tmp_path):
    inbox, processing, processed, failed = (tmp_path / name for name in ("inbox", "processing", "processed", "failed"))
    for path in (inbox, processing, processed, failed):
        path.mkdir()
    unrelated = processing / "课程.mp4"
    unrelated.write_bytes(b"unrelated media")
    interrupted = processing / "课程 (1).mp4"
    interrupted.write_bytes(b"original")
    stat = interrupted.stat()
    store = JobStore(tmp_path / "jobs.sqlite")
    job_id = store.create_job("课程.mp4", unrelated, stat.st_size, stat.st_mtime)
    store.claim_pending()

    recover_jobs(store, inbox, processing, processed, failed, tmp_path / "output")

    assert unrelated.read_bytes() == b"unrelated media"
    assert (inbox / interrupted.name).read_bytes() == b"original"
    assert store.get(job_id).source_path == inbox / interrupted.name
