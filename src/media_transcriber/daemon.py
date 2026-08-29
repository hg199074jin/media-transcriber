"""Serial inbox processing for V1.1."""

import os
import time
from pathlib import Path

from watchfiles import watch

from .config import DATA_ROOT, ORICO_ROOT, Settings
from .media import SUPPORTED_EXTENSIONS
from .pipeline import run_transcription
from .state import JobStore
from .watcher import claim_to_processing, is_stable


def watch_inbox(settings: Settings, *, once: bool = False) -> None:
    if not ORICO_ROOT.is_dir():
        _warn_mount_missing()
        return
    inbox, processing, processed, failed = _ensure_dirs()
    store = JobStore(DATA_ROOT / "state" / "jobs.sqlite")
    while True:
        process_pending(inbox, processing, processed, failed, store, settings)
        if once:
            return
        for _changes in watch(inbox, debounce=1000, step=5000):
            process_pending(inbox, processing, processed, failed, store, settings)


def process_pending(inbox: Path, processing: Path, processed: Path, failed: Path, store: JobStore, settings: Settings) -> None:
    for source in sorted(inbox.iterdir()):
        if source.suffix.lower() not in SUPPORTED_EXTENSIONS or not source.is_file():
            continue
        try:
            if not is_stable(source):
                continue
            stat = source.stat()
            job_id = store.create_job(source.name, source, stat.st_size, stat.st_mtime)
            moved = claim_to_processing(source, processing)
            store.set_source_path(job_id, moved)
            try:
                result = run_transcription(moved, settings)
                archived = processed / moved.name
                os.replace(moved, archived)
                store.set_status(job_id, "success", output_path=result.output_dir)
            except Exception as exc:
                archived = failed / moved.name
                os.replace(moved, archived)
                _write_error(failed / f"{moved.name}.error.txt", str(exc))
                store.set_status(job_id, "failed", error=str(exc))
        except (FileNotFoundError, FileExistsError, OSError):
            continue


def _ensure_dirs() -> tuple[Path, Path, Path, Path]:
    paths = tuple(DATA_ROOT / name for name in ("inbox", "processing", "processed", "failed"))
    for path in paths:
        path.mkdir(parents=True, exist_ok=True)
    return paths  # type: ignore[return-value]


def _write_error(path: Path, message: str) -> None:
    temp = path.with_name(f".{path.name}.tmp")
    temp.write_text(message + "\n", encoding="utf-8")
    os.replace(temp, path)


def _warn_mount_missing() -> None:
    log_dir = Path.home() / "Library" / "Logs" / "media-transcriber"
    log_dir.mkdir(parents=True, exist_ok=True)
    with (log_dir / "watcher.log").open("a", encoding="utf-8") as handle:
        handle.write("ORICO is not mounted; retrying on next launch interval\n")
