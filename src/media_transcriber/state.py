"""SQLite job state for the serial V1.1 watcher."""

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


STATUSES = ("pending", "processing", "success", "failed")


@dataclass(frozen=True, slots=True)
class Job:
    id: int
    source_name: str
    source_path: Path
    size_bytes: int
    mtime: float
    status: str
    output_path: Path | None
    error: str | None
    attempts: int


class JobStore:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_name TEXT NOT NULL,
                    source_path TEXT NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    mtime REAL NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('pending','processing','success','failed')),
                    output_path TEXT,
                    error TEXT,
                    attempts INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    started_at TEXT,
                    finished_at TEXT
                )"""
            )

    def create_job(self, source_name: str, source_path: Path, size_bytes: int, mtime: float) -> int:
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO jobs(source_name,source_path,size_bytes,mtime,status,created_at) VALUES(?,?,?,?,?,?)",
                (source_name, str(source_path), size_bytes, mtime, "pending", _now()),
            )
            return int(cursor.lastrowid)

    def claim_pending(self) -> Job | None:
        with self._connect() as conn:
            row = conn.execute("SELECT id FROM jobs WHERE status='pending' ORDER BY id LIMIT 1").fetchone()
            if row is None:
                return None
            conn.execute(
                "UPDATE jobs SET status='processing', started_at=?, attempts=attempts+1 WHERE id=? AND status='pending'",
                (_now(), row[0]),
            )
        return self.get(int(row[0]))

    def set_status(self, job_id: int, status: str, *, output_path: Path | None = None, error: str | None = None) -> None:
        if status not in STATUSES:
            raise ValueError(f"invalid status: {status}")
        with self._connect() as conn:
            conn.execute(
                "UPDATE jobs SET status=?, output_path=COALESCE(?, output_path), error=?, finished_at=? WHERE id=?",
                (status, str(output_path) if output_path else None, error, _now() if status in {"success", "failed"} else None, job_id),
            )

    def set_source_path(self, job_id: int, source_path: Path) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE jobs SET source_path=? WHERE id=?", (str(source_path), job_id))

    def reset_failed(self, job_id: int | None = None) -> int:
        with self._connect() as conn:
            if job_id is None:
                cursor = conn.execute("UPDATE jobs SET status='pending', error=NULL WHERE status='failed'")
            else:
                cursor = conn.execute("UPDATE jobs SET status='pending', error=NULL WHERE id=? AND status='failed'", (job_id,))
            return cursor.rowcount

    def get(self, job_id: int) -> Job:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        if row is None:
            raise KeyError(job_id)
        return _job(row)

    def counts(self) -> dict[str, int]:
        counts = {status: 0 for status in STATUSES}
        with self._connect() as conn:
            for status, count in conn.execute("SELECT status, COUNT(*) FROM jobs GROUP BY status"):
                counts[status] = int(count)
        return counts

    def reconcile(self, jobs: dict[int, tuple[Path, Path]]) -> None:
        for job_id, (_source, output) in jobs.items():
            if (output / f"{output.name}.md").is_file() and (output / "metadata.yaml").is_file():
                self.set_status(job_id, "success", output_path=output)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn


def _job(row: sqlite3.Row) -> Job:
    return Job(
        id=row["id"], source_name=row["source_name"], source_path=Path(row["source_path"]),
        size_bytes=row["size_bytes"], mtime=row["mtime"], status=row["status"],
        output_path=Path(row["output_path"]) if row["output_path"] else None,
        error=row["error"], attempts=row["attempts"],
    )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()
