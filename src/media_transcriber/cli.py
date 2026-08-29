"""Typer command line interface."""

from dataclasses import replace
from pathlib import Path
import shutil
import sqlite3
import sys

import typer
from rich.console import Console

from .config import DATA_ROOT, ORICO_ROOT, MODEL_NAME, Settings
from .daemon import requeue_failed, watch_inbox
from .pipeline import run_transcription
from .state import JobStore

app = typer.Typer(no_args_is_help=True, help="Media → clean Markdown")
console = Console()


@app.command()
def transcribe(
    file: Path = typer.Argument(..., exists=True, readable=True),
    config: Path | None = typer.Option(None, "--config", exists=True, readable=True),
    output: Path | None = typer.Option(None, "--output"),
    language: str | None = typer.Option(None, "--language"),
    timestamp: str | None = typer.Option(None, "--timestamp"),
    glossary: str | None = typer.Option(None, "--glossary"),
    hotword: list[str] | None = typer.Option(None, "--hotword"),
    device: str | None = typer.Option(None, "--device"),
    force: bool = typer.Option(False, "--force"),
    keep_audio: bool = typer.Option(False, "--keep-audio"),
    debug: bool = typer.Option(False, "--debug"),
) -> None:
    """Transcribe one supported media file; source media is never overwritten."""
    loaded = Settings.from_file(config)
    settings = replace(
        loaded,
        language=language or loaded.language,
        timestamp=timestamp or loaded.timestamp,
        device=device or loaded.device,
        output_root=output or loaded.output_root,
    )
    try:
        result = run_transcription(
            file,
            settings,
            glossary_name=glossary,
            hotwords=hotword,
            force=force,
            keep_audio=keep_audio,
        )
    except Exception as exc:  # CLI boundary: show concise failure and non-zero exit.
        if debug:
            raise
        console.print(f"[red]转写失败：{exc}[/red]")
        raise typer.Exit(code=1) from exc
    console.print(f"Markdown: {result.markdown_path}")
    console.print(f"Metadata: {result.metadata_path}")
    device_info = result.metadata.get("device", {})
    console.print(f"Device: {device_info.get('actual', 'unknown')}")


@app.command()
def doctor() -> None:
    """Check the verified local toolchain and ORICO data paths."""
    checks = _doctor_checks()
    for name, ok in checks.items():
        console.print(f"{'✓' if ok else '✗'} {name}")
    if not all(ok for name, ok in checks.items() if name != "MPS"):
        raise typer.Exit(code=1)


@app.command()
def watch(
    config: Path | None = typer.Option(None, "--config", exists=True, readable=True),
) -> None:
    """Process the ORICO inbox serially; safe to run under LaunchAgent."""
    watch_inbox(Settings.from_file(config))


@app.command()
def retry(
    job_id: int | None = typer.Argument(None),
    all_failed: bool = typer.Option(False, "--all-failed"),
) -> None:
    """Move one failed job, or all failed jobs, back to pending."""
    if job_id is None and not all_failed:
        raise typer.BadParameter("provide JOB_ID or --all-failed")
    store = JobStore(DATA_ROOT / "state" / "jobs.sqlite")
    inbox = DATA_ROOT / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    count = requeue_failed(store, inbox, None if all_failed else job_id)
    console.print(f"Requeued: {count}")


@app.command()
def status() -> None:
    """Show SQLite job counts."""
    counts = JobStore(DATA_ROOT / "state" / "jobs.sqlite").counts()
    for name in ("pending", "processing", "success", "failed"):
        console.print(f"{name.capitalize():12} {counts[name]}")
    active = JobStore(DATA_ROOT / "state" / "jobs.sqlite").active_job()
    if active is None:
        console.print("Active       none")
    else:
        console.print(f"Active       {active.id} {active.status} {active.source_name}")


def _importable(name: str) -> bool:
    try:
        __import__(name)
    except Exception:
        return False
    return True


def _doctor_checks() -> dict[str, bool]:
    orico = ORICO_ROOT.is_dir()
    if orico:
        for directory in (
            DATA_ROOT / "output",
            DATA_ROOT / "state" / "tmp",
        ):
            directory.mkdir(parents=True, exist_ok=True)
    mps = False
    if _importable("torch"):
        try:
            import torch

            mps = bool(torch.backends.mps.is_available())
        except (AttributeError, RuntimeError):
            mps = False
    nano_cache = Path("/Users/sandro/.cache/modelscope/models/FunAudioLLM--Fun-ASR-Nano-2512/snapshots/master")
    vad_cache = Path("/Users/sandro/.cache/modelscope/models/iic--speech_fsmn_vad_zh-cn-16k-common-pytorch/snapshots/master")
    sqlite_ready = False
    if orico:
        try:
            with sqlite3.connect(":memory:") as conn:
                conn.execute("select 1")
                sqlite_ready = True
        except sqlite3.Error:
            pass
    disk_ok = False
    if orico:
        disk_ok = shutil.disk_usage(ORICO_ROOT).free >= 1_000_000_000
    return {
        "ORICO": orico,
        "Python 3.12": sys.version_info[:2] == (3, 12),
        "uv": shutil.which("uv") is not None,
        "FFmpeg": Path("/opt/homebrew/bin/ffmpeg").is_file(),
        "ffprobe": Path("/opt/homebrew/bin/ffprobe").is_file(),
        "PyTorch": _importable("torch"),
        "MPS": mps,
        "FunASR": _importable("funasr"),
        f"Nano model ({MODEL_NAME})": nano_cache.is_dir(),
        "FSMN-VAD": vad_cache.is_dir(),
        "Nano/VAD revision": nano_cache.is_dir() and vad_cache.is_dir(),
        "inbox writable": _writable(DATA_ROOT / "inbox", orico),
        "output writable": _writable(DATA_ROOT / "output", orico),
        "temp writable": _writable(DATA_ROOT / "state" / "tmp", orico),
        "SQLite": sqlite_ready,
        "disk space": disk_ok,
    }


def _writable(path: Path, mounted: bool) -> bool:
    if not mounted:
        return False
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".doctor-write-test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        return True
    except OSError:
        return False
