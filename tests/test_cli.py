from typer.testing import CliRunner

from media_transcriber.cli import app
from media_transcriber.state import JobStore


def test_cli_does_not_expose_model_selector():
    result = CliRunner().invoke(app, ["transcribe", "--help"])
    assert result.exit_code == 0
    assert "--model" not in result.stdout


def test_doctor_reports_mps_revisions_and_storage_checks():
    result = CliRunner().invoke(app, ["doctor"])
    assert result.exit_code == 0
    for label in ("MPS", "Nano/VAD revision", "SQLite", "disk space"):
        assert label in result.stdout


def test_doctor_allows_cpu_capable_auto_mode_when_mps_is_unavailable(monkeypatch):
    monkeypatch.setattr("media_transcriber.cli._doctor_checks", lambda: {"ORICO": True, "MPS": False})

    result = CliRunner().invoke(app, ["doctor"])

    assert result.exit_code == 0
    assert "✗ MPS" in result.stdout


def test_status_includes_the_current_active_job(monkeypatch, tmp_path):
    monkeypatch.setattr("media_transcriber.cli.DATA_ROOT", tmp_path)
    store = JobStore(tmp_path / "state" / "jobs.sqlite")
    job_id = store.create_job("课程.mp4", tmp_path / "processing" / "课程.mp4", 10, 1.0)
    store.claim_pending()

    result = CliRunner().invoke(app, ["status"])

    assert result.exit_code == 0
    assert f"Active       {job_id} processing 课程.mp4" in result.stdout


def test_transcribe_loads_itn_from_an_explicit_config_file(monkeypatch, tmp_path):
    source = tmp_path / "course.mp3"
    source.write_bytes(b"source")
    config = tmp_path / "config.yaml"
    config.write_text("model:\n  itn: false\n", encoding="utf-8")
    observed = {}

    def capture_settings(file, settings, **kwargs):
        observed["itn"] = settings.itn
        return type(
            "Result",
            (),
            {
                "markdown_path": tmp_path / "course.md",
                "metadata_path": tmp_path / "metadata.yaml",
                "metadata": {"device": {"actual": "cpu"}},
            },
        )()

    monkeypatch.setattr("media_transcriber.cli.run_transcription", capture_settings)

    result = CliRunner().invoke(app, ["transcribe", str(source), "--config", str(config)])

    assert result.exit_code == 0
    assert observed["itn"] is False
