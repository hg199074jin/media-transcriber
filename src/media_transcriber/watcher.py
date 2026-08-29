"""Serial inbox watcher primitives for V1.1."""

import os
import time
from pathlib import Path
from typing import Callable

from .config import SUPPORTED_DEVICES, SUPPORTED_LANGUAGES, SUPPORTED_TIMESTAMPS


def is_stable(
    path: Path,
    *,
    stable_seconds: int = 15,
    sample_interval: int = 5,
    stat: Callable[[Path], tuple[int, float]] | None = None,
    sleeper: Callable[[float], None] = time.sleep,
) -> bool:
    stat_fn = stat or _stat
    samples = max(1, stable_seconds // sample_interval)
    previous = stat_fn(path)
    for _ in range(samples):
        sleeper(sample_interval)
        current = stat_fn(path)
        if current != previous:
            return False
        previous = current
    return True


def claim_to_processing(source: Path, processing_dir: Path) -> Path:
    source = Path(source)
    processing_dir = Path(processing_dir)
    if source.stat().st_dev != processing_dir.stat().st_dev:
        raise ValueError("inbox and processing must be on the same volume")
    processing_dir.mkdir(parents=True, exist_ok=True)
    target = processing_dir / source.name
    if target.exists():
        raise FileExistsError(target)
    os.replace(source, target)
    return target


def _stat(path: Path) -> tuple[int, float]:
    info = path.stat()
    return info.st_size, info.st_mtime
