"""Serial inbox processing, recovery, and retry support for V1.1."""

from contextlib import contextmanager
import fcntl
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import shutil
from typing import Iterator

import yaml
from watchfiles import watch

from .config import DATA_ROOT, ORICO_ROOT, Settings
from .media import SUPPORTED_EXTENSIONS
from .pipeline import run_transcription
from .state import Job, JobStore
from .watcher import claim_to_processing, is_stable, move_to_directory


def watch_inbox(settings: Settings, *, once: bool = False) -> None:
    if not ORICO_ROOT.is_dir():
        _warn("ORICO is not mounted; retrying on next launch interval")
        return
    _validate_watcher_settings(settings)
    inbox, processing, processed, failed = _ensure_dirs()
    store = JobStore(DATA_ROOT / "state" / "jobs.sqlite")
    with _watcher_lock(DATA_ROOT / "state" / "watcher.lock") as acquired:
        if not acquired:
            _warn("another watcher owns the serial ASR lock; exiting")
            return
        recover_jobs(store, inbox, processing, processed, failed, settings.output_root)
        while True:
            process_pending(inbox, processing, processed, failed, store, settings)
            if once:
                return
            for _changes in watch(inbox, debounce=1000, step=5000):
                process_pending(inbox, processing, processed, failed, store, settings)


def process_pending(
    inbox: Path,
    processing: Path,
    processed: Path,
    failed: Path,
    store: JobStore,
    settings: Settings,
) -> None:
    for source in sorted(inbox.iterdir()):
        if source.suffix.lower() not in SUPPORTED_EXTENSIONS or not source.is_file():
            continue
        try:
            if not is_stable(source):
                continue
            stat = source.stat()
            job_id = store.find_or_create_pending(source.name, source, stat.st_size, stat.st_mtime)
            moved = claim_to_processing(
                source,
                processing,
                on_target=lambda target: store.set_source_path(job_id, target),
            )
            store.mark_processing(job_id, moved)
            try:
                result = run_transcription(moved, settings)
                archived = _move_for_job(moved, processed, store, job_id)
                store.set_status(job_id, "success", output_path=result.output_dir)
            except Exception as exc:
                if moved.exists():
                    archived = _move_for_job(moved, failed, store, job_id)
                    _write_error(failed / f"{archived.name}.error.txt", str(exc))
                store.set_status(job_id, "failed", error=str(exc))
        except (FileNotFoundError, FileExistsError, OSError, RuntimeError) as exc:
            _warn(f"skipped inbox item {source.name}: {exc}")


def requeue_failed(store: JobStore, inbox: Path, job_id: int | None = None) -> int:
    count = 0
    for job in store.failed_jobs(job_id):
        source = job.source_path
        if not source.is_file():
            continue
        moved = _move_for_job(source, inbox, store, job.id)
        store.mark_pending(job.id, moved)
        count += 1
    return count


def recover_jobs(
    store: JobStore,
    inbox: Path,
    processing: Path,
    processed: Path,
    failed: Path,
    output_root: Path,
) -> None:
    for job in store.jobs_with_status("pending", "processing"):
        source = _locate_source(job, inbox, processing, processed, failed)
        if source is None:
            store.set_status(job.id, "failed", error="recovery could not locate source media")
            continue
        output = output_root / source.stem
        if source.parent == processed:
            store.set_source_path(job.id, source)
            if _successful_output(output):
                store.set_status(job.id, "success", output_path=output)
            else:
                store.set_status(job.id, "failed", error="processed source has no published success output")
            continue
        if source.parent == failed:
            store.set_source_path(job.id, source)
            store.set_status(job.id, "failed", error=job.error or "recovered failed source")
            continue
        if _successful_output(output):
            _move_for_job(source, processed, store, job.id)
            store.set_status(job.id, "success", output_path=output)
            continue
        _cleanup_staging(output_root, Path(job.source_name).stem)
        if source.parent == processing:
            source = _move_for_job(source, inbox, store, job.id)
        store.mark_pending(job.id, source)


def _move_for_job(source: Path, destination: Path, store: JobStore, job_id: int) -> Path:
    return move_to_directory(
        source,
        destination,
        on_target=lambda target: store.set_source_path(job_id, target),
    )


def _locate_source(job: Job, *directories: Path) -> Path | None:
    if _matches_job(job.source_path, job):
        return job.source_path
    for directory in directories:
        candidate = directory / job.source_name
        if _matches_job(candidate, job):
            return candidate
        suffix = Path(job.source_name).suffix
        stem = job.source_name[: -len(suffix)] if suffix else job.source_name
        matches = [
            path for path in directory.glob(f"{stem} (*){suffix}")
            if _matches_job(path, job)
        ]
        if len(matches) == 1:
            return matches[0]
    return None


def _matches_job(path: Path, job: Job) -> bool:
    try:
        stat = path.stat()
    except FileNotFoundError:
        return False
    return path.is_file() and stat.st_size == job.size_bytes and stat.st_mtime == job.mtime


def _successful_output(output: Path) -> bool:
    metadata = output / "metadata.yaml"
    if not (output / f"{output.name}.md").is_file() or not metadata.is_file():
        return False
    try:
        content = yaml.safe_load(metadata.read_text(encoding="utf-8"))
        return isinstance(content, dict) and content.get("status") == "success"
    except yaml.YAMLError:
        return False


def _cleanup_staging(output_root: Path, stem: str) -> None:
    for stage in output_root.glob(f".{stem}.staging-*"):
        if stage.is_dir():
            shutil.rmtree(stage, ignore_errors=True)


def _ensure_dirs() -> tuple[Path, Path, Path, Path]:
    paths = tuple(DATA_ROOT / name for name in ("inbox", "processing", "processed", "failed"))
    for path in paths:
        path.mkdir(parents=True, exist_ok=True)
    return paths  # type: ignore[return-value]


def _validate_watcher_settings(settings: Settings) -> None:
    root = ORICO_ROOT.resolve()
    for label, path in (("output root", settings.output_root), ("temporary-audio root", settings.temp_root)):
        try:
            Path(path).expanduser().resolve().relative_to(root)
        except ValueError as exc:
            raise ValueError(f"{label} must be inside {ORICO_ROOT}") from exc


def _write_error(path: Path, message: str) -> None:
    temp = path.with_name(f".{path.name}.tmp")
    temp.write_text(message + "\n", encoding="utf-8")
    temp.replace(path)


@contextmanager
def _watcher_lock(path: Path) -> Iterator[bool]:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = path.open("a+")
    try:
        try:
            fcntl.flock(descriptor.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        yield True
    finally:
        try:
            fcntl.flock(descriptor.fileno(), fcntl.LOCK_UN)
        finally:
            descriptor.close()


def _warn(message: str) -> None:
    log_dir = Path.home() / "Library" / "Logs" / "media-transcriber"
    log_dir.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        log_dir / "watcher.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    try:
        handler.emit(logging.makeLogRecord({"msg": message, "levelno": logging.WARNING, "levelname": "WARNING"}))
    finally:
        handler.close()
