from typer.testing import CliRunner

from media_transcriber.cli import app


def test_cli_does_not_expose_model_selector():
    result = CliRunner().invoke(app, ["transcribe", "--help"])
    assert result.exit_code == 0
    assert "--model" not in result.stdout


def test_doctor_reports_mps_revisions_and_storage_checks():
    result = CliRunner().invoke(app, ["doctor"])
    assert result.exit_code == 0
    for label in ("MPS", "Nano/VAD revision", "SQLite", "disk space"):
        assert label in result.stdout
