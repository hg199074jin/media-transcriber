from media_transcriber.state import JobStore


def test_recover_processing_job_with_published_outputs_marks_success(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite")
    source = tmp_path / "processing" / "课程.mp4"
    source.parent.mkdir()
    source.write_bytes(b"video")
    job_id = store.create_job("课程.mp4", source, 5, 1.0)
    store.claim_pending()
    output = tmp_path / "output" / "课程"
    output.mkdir(parents=True)
    (output / "课程.md").write_text("ok", encoding="utf-8")
    (output / "metadata.yaml").write_text("status: success\n", encoding="utf-8")
    store.reconcile({job_id: (source, output)})
    assert store.get(job_id).status == "success"
