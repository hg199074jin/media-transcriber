"""Serial inbox watcher primitives for V1.1."""

import ctypes
import errno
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


def claim_to_processing(
    source: Path,
    processing_dir: Path,
    *,
    on_target: Callable[[Path], None] | None = None,
) -> Path:
    return move_to_directory(source, processing_dir, on_target=on_target)


def move_to_directory(
    source: Path,
    destination_dir: Path,
    *,
    on_target: Callable[[Path], None] | None = None,
) -> Path:
    source = Path(source)
    destination_dir = Path(destination_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)
    if source.stat().st_dev != destination_dir.stat().st_dev:
        raise ValueError("source and destination must be on the same volume")
    for target in _destination_candidates(destination_dir, source.name):
        if on_target:
            on_target(target)
        try:
            _rename_no_replace(source, target)
        except FileExistsError:
            continue
        return target
    raise RuntimeError("unreachable")


def _destination_candidates(directory: Path, filename: str):
    yield directory / filename
    suffix = Path(filename).suffix
    stem = filename[: -len(suffix)] if suffix else filename
    index = 1
    while True:
        yield directory / f"{stem} ({index}){suffix}"
        index += 1


def _rename_no_replace(source: Path, target: Path) -> None:
    """Use Darwin's atomic RENAME_EXCL operation to preserve existing media."""
    libc = ctypes.CDLL(None, use_errno=True)
    renamex_np = libc.renamex_np
    renamex_np.argtypes = (ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint)
    renamex_np.restype = ctypes.c_int
    if renamex_np(os.fsencode(source), os.fsencode(target), 0x00000004) == 0:
        return
    code = ctypes.get_errno()
    if code == errno.EEXIST:
        raise FileExistsError(target)
    raise OSError(code, os.strerror(code), target)


def _stat(path: Path) -> tuple[int, float]:
    info = path.stat()
    return info.st_size, info.st_mtime
