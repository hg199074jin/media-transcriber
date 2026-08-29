from pathlib import Path

from media_transcriber.state import JobStore


def test_job_store_claims_one_pending_job_and_counts_statuses(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite")
    job_id = store.create_job("课程.mp4", tmp_path / "课程.mp4", 10, 1.0)
    job = store.claim_pending()
    assert job.id == job_id
    assert job.status == "processing"
    assert store.counts()["processing"] == 1
    store.set_status(job_id, "success")
    assert store.counts()["success"] == 1


def test_job_store_does_not_expose_legacy_output_only_reconciliation():
    assert not hasattr(JobStore, "reconcile")
