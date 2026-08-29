"""V1.0 one-shot media-to-Markdown pipeline."""

import os
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import DATA_ROOT, ORICO_ROOT, Settings
from .ffmpeg import extract_audio
from .formatter import FormatOptions, render_markdown
from .glossary import load_glossary
from .media import probe_media
from .metadata import build_metadata, dump_metadata
from .nano import NanoTranscriber
from .normalize import normalize_result


@dataclass(frozen=True, slots=True)
class RunResult:
    output_dir: Path
    markdown_path: Path
    metadata_path: Path
    metadata: dict[str, Any]


def run_transcription(
    source: Path,
    settings: Settings,
    *,
    transcriber: NanoTranscriber | Any | None = None,
    glossary_name: str | None = None,
    hotwords: list[str] | None = None,
    force: bool = False,
    keep_audio: bool = False,
) -> RunResult:
    if not ORICO_ROOT.is_dir():
        raise RuntimeError("/Volumes/ORICO is not mounted")
    source = Path(source).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    output_dir = Path(settings.output_root) / source.stem
    if output_dir.exists() and not force:
        raise FileExistsError(f"output already exists: {output_dir}; use --force explicitly")

    info = probe_media(source)
    glossary = load_glossary(glossary_name or settings.glossary_default, hotwords)
    active_transcriber = transcriber or NanoTranscriber(
        device=settings.device,
        model_revision=settings.model_revision,
        vad_revision=settings.vad_revision,
    )
    artifact = None
    try:
        artifact = extract_audio(source, settings.temp_root)
        raw = active_transcriber.transcribe(artifact.path, settings.language, glossary.words)
        segments = normalize_result(raw.result)
        markdown = render_markdown(
            source.stem,
            segments,
            FormatOptions(
                timestamp=settings.timestamp,
                paragraph_target_chars=settings.paragraph_target_chars,
                paragraph_max_chars=settings.paragraph_max_chars,
            ),
        )
        runtime = dict(active_transcriber.runtime_metadata())
        device = dict(runtime.get("device", {"requested": settings.device, "actual": settings.device}))
        runtime["device"] = dict(device)
        metadata = build_metadata(
            title=source.stem,
            source_filename=source.name,
            source_type=info.media_type,
            duration_seconds=info.duration_seconds,
            size_bytes=info.size_bytes,
            language=settings.language,
            device=device,
            runtime=runtime,
            glossary_name=glossary.name,
            glossary_count=len(glossary.words),
            timestamp_mode=settings.timestamp,
        )
        markdown_path, metadata_path = _publish(
            output_dir, markdown, metadata, force=force
        )
        return RunResult(output_dir, markdown_path, metadata_path, metadata)
    finally:
        if artifact is not None and not keep_audio:
            try:
                artifact.path.unlink(missing_ok=True)
            except OSError:
                pass


def _publish(
    output_dir: Path,
    markdown: str,
    metadata: dict[str, Any],
    *,
    force: bool,
) -> tuple[Path, Path]:
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    stage = output_dir.parent / f".{output_dir.name}.staging-{uuid.uuid4().hex}"
    stage.mkdir()
    md_stage = stage / f"{output_dir.name}.md"
    metadata_stage = stage / "metadata.yaml"
    try:
        md_stage.write_text(markdown, encoding="utf-8")
        dump_metadata(metadata_stage, metadata)
        if output_dir.exists():
            if not force:
                raise FileExistsError(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            os.replace(md_stage, output_dir / md_stage.name)
            os.replace(metadata_stage, output_dir / metadata_stage.name)
        else:
            os.replace(stage, output_dir)
    finally:
        if stage.exists():
            shutil.rmtree(stage, ignore_errors=True)
    return output_dir / md_stage.name, output_dir / metadata_stage.name
