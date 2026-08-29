"""SQLite job state for the serial V1.1 watcher."""

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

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
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT id FROM jobs WHERE status='pending' ORDER BY id LIMIT 1").fetchone()
            if row is None:
                return None
            claimed = conn.execute(
                "UPDATE jobs SET status='processing', started_at=?, attempts=attempts+1 WHERE id=? AND status='pending'",
                (_now(), row[0]),
            )
            if claimed.rowcount != 1:
                return None
        return self.get(int(row[0]))

    def find_or_create_pending(self, source_name: str, source_path: Path, size_bytes: int, mtime: float) -> int:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id FROM jobs WHERE source_path=? AND status='pending' ORDER BY id DESC LIMIT 1",
                (str(source_path),),
            ).fetchone()
            if row is not None:
                return int(row[0])
            cursor = conn.execute(
                "INSERT INTO jobs(source_name,source_path,size_bytes,mtime,status,created_at) VALUES(?,?,?,?,?,?)",
                (source_name, str(source_path), size_bytes, mtime, "pending", _now()),
            )
            return int(cursor.lastrowid)

    def mark_processing(self, job_id: int, source_path: Path) -> None:
        with self._connect() as conn:
            updated = conn.execute(
                """UPDATE jobs SET source_path=?, status='processing', started_at=?,
                   finished_at=NULL, attempts=attempts+1 WHERE id=? AND status='pending'""",
                (str(source_path), _now(), job_id),
            )
            if updated.rowcount != 1:
                raise RuntimeError(f"job {job_id} is not pending")

    def mark_pending(self, job_id: int, source_path: Path) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE jobs SET source_path=?, status='pending', error=NULL, finished_at=NULL WHERE id=?",
                (str(source_path), job_id),
            )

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

    def failed_jobs(self, job_id: int | None = None) -> list[Job]:
        query = "SELECT * FROM jobs WHERE status='failed'"
        params: tuple[object, ...] = ()
        if job_id is not None:
            query += " AND id=?"
            params = (job_id,)
        with self._connect() as conn:
            rows = conn.execute(query + " ORDER BY id", params).fetchall()
        return [_job(row) for row in rows]

    def jobs_with_status(self, *statuses: str) -> list[Job]:
        if not statuses:
            return []
        if any(status not in STATUSES for status in statuses):
            raise ValueError("invalid job status")
        placeholders = ",".join("?" for _ in statuses)
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM jobs WHERE status IN ({placeholders}) ORDER BY id", statuses
            ).fetchall()
        return [_job(row) for row in rows]

    def active_job(self) -> Job | None:
        with self._connect() as conn:
            row = conn.execute(
                """SELECT * FROM jobs WHERE status IN ('processing', 'pending')
                   ORDER BY CASE status WHEN 'processing' THEN 0 ELSE 1 END, id LIMIT 1"""
            ).fetchone()
        return _job(row) if row else None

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
