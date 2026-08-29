# Media Transcriber Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task with review checkpoints.

**Goal:** Build the Mac mini M4 V1.0 media-to-Markdown transcriber specified in `/Users/sandro/Downloads/writing-block.md`, then add V1.1 inbox automation only after V1.0 acceptance.

**Architecture:** A single Python package exposes a Typer CLI. V1.0 validates immutable source media, probes and normalizes audio through FFmpeg, invokes one `FunAudioLLM/Fun-ASR-Nano-2512` adapter with FSMN-VAD, normalizes real model results into typed segments, formats sparse-timestamp Markdown plus metadata, and atomically publishes outputs on ORICO. V1.1 adds a SQLite-backed serial watcher, same-volume atomic moves, recovery, and a launchd plist without changing ASR behavior.

**Tech Stack:** Python 3.12, uv, Typer, Rich, PyYAML, PyTorch/torchaudio, FunASR, ModelScope, tiktoken, huggingface_hub, soundfile, FFmpeg/ffprobe, sqlite3, watchfiles, pytest.

**Spec:** `/Users/sandro/Downloads/writing-block.md`

## Global Constraints

- Target machine: Mac mini M4, 24GB, Apple Silicon arm64, macOS 26.5.1 snapshot; re-verify before each implementation milestone.
- Code root: `/Volumes/ORICO/Projects/media-transcriber`; data root: `/Volumes/ORICO/MediaTranscriber`.
- Use only `FunAudioLLM/Fun-ASR-Nano-2512` plus `fsmn-vad`; no alternate ASR, diarization, summarization, GUI, web, Docker, or concurrent ASR.
- Never delete, overwrite, or move source media in V1.0; V1.1 may atomically move it only between ORICO inbox/processing/processed/failed directories.
- `--device auto` may resolve to CPU and must record requested and actual device; `--device mps` must fail if real MPS inference is not verified.
- Sparse VAD/audio-offset timestamps are optional presentation metadata; character timestamps are never a hard dependency.
- All Python dependencies are project-local and managed by uv; no global pip installs.
- V1.0 must pass a real Nano + MPS/CPU smoke test before watcher or Skill work.

---

### Task 1: Initialize the project and test harness

**Files:**
- Create: `pyproject.toml`, `uv.lock`, `.gitignore`, `README.md`
- Create: `docs/superpowers/plans/2026-08-30-media-transcriber.md`
- Test: `tests/test_project_bootstrap.py`

**Interfaces:**
- Produces a Python 3.12 package named `media-transcriber`, a `media-transcriber` console script, and pytest configuration.

- [ ] **Step 1: Initialize only after empty-directory checks**

```bash
test -d /Volumes/ORICO
test -z "$(find /Volumes/ORICO/Projects/media-transcriber -mindepth 1 -maxdepth 1 -print -quit)"
test ! -e /Volumes/ORICO/Projects/media-transcriber/.git
cd /Volumes/ORICO/Projects/media-transcriber
uv init --package
uv python pin 3.12
git init
```

- [ ] **Step 2: Add project dependencies and test tooling**

```bash
uv add torch torchaudio funasr modelscope tiktoken huggingface_hub soundfile typer rich pyyaml
uv add --dev pytest
```

- [ ] **Step 3: Write a failing import/entry-point test**

```python
def test_package_exposes_version_and_cli_entrypoint():
    import media_transcriber
    assert media_transcriber.__version__
```

- [ ] **Step 4: Run the test and confirm the expected missing-package failure**

```bash
uv run pytest tests/test_project_bootstrap.py -q
```

- [ ] **Step 5: Add minimal package scaffold, metadata, and ignore rules; rerun test**

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml uv.lock .gitignore README.md src tests docs
git commit -m "chore: initialize media transcriber project"
```

### Task 2: Implement safe configuration and environment validation

**Files:**
- Create: `src/media_transcriber/config.py`
- Create: `src/media_transcriber/models.py`
- Create: `tests/test_config.py`, `tests/test_models.py`

**Interfaces:**
- `Settings.from_file(path: Path | None) -> Settings`
- `resolve_device(requested: str, probe: Callable[[], bool]) -> DeviceResolution`
- `Segment(start: float, end: float, text: str)`
- `SUPPORTED_EXTENSIONS`, `ORICO_ROOT`, `DATA_ROOT`

- [ ] **Step 1: Write failing tests for defaults, enum validation, ORICO paths, strict MPS, and Segment invariants.**
- [ ] **Step 2: Run `uv run pytest tests/test_config.py tests/test_models.py -q`; confirm failures are due to missing interfaces.**
- [ ] **Step 3: Implement minimal immutable settings and validation.**
- [ ] **Step 4: Rerun focused tests, then `uv run pytest -q`.**
- [ ] **Step 5: Commit.**

### Task 3: Build and verify the Nano smoke-test gate

**Files:**
- Create: `src/media_transcriber/nano.py`
- Create: `scripts/nano_smoke_test.py`
- Create: `tests/test_nano.py`
- Create: `docs/runtime/nano-smoke-test.md`

**Interfaces:**
- `NanoTranscriber(device: str, model_revision: str | None = None, vad_revision: str | None = None)`
- `NanoTranscriber.transcribe(audio_path: Path, language: str, hotwords: list[str]) -> RawTranscription`
- `NanoTranscriber.runtime_metadata() -> dict[str, object]`

- [ ] **Step 1: Write unit tests against an injected model factory and a captured real-result fixture; test no silent MPS fallback.**
- [ ] **Step 2: Run focused tests and confirm red.**
- [ ] **Step 3: Implement the smallest adapter around the installed FunASR API, preserving the exact smoke-test code path.**
- [ ] **Step 4: Run the smoke script against a 1–2 minute Chinese sample, first probing MPS and then the requested device; record package versions, hub, Nano/VAD revisions, local paths, requested/actual device, duration, and text in `docs/runtime/nano-smoke-test.md`.**
- [ ] **Step 5: Require successful real inference before proceeding; if `--device mps` cannot run, keep auto/CPU semantics explicit and document the blocker.**
- [ ] **Step 6: Commit the adapter, fixture, script, and runtime record.**

### Task 4: Implement media probing and ORICO-scoped FFmpeg extraction

**Files:**
- Create: `src/media_transcriber/media.py`, `src/media_transcriber/ffmpeg.py`
- Create: `tests/test_media.py`, `tests/test_ffmpeg.py`

**Interfaces:**
- `probe_media(path: Path) -> MediaInfo`
- `extract_audio(source: Path, temp_root: Path) -> AudioArtifact`

- [ ] **Step 1: Write failing tests for supported extensions, quoted Chinese/space paths, ffprobe parsing, and 16kHz mono WAV output.**
- [ ] **Step 2: Verify red with focused pytest.**
- [ ] **Step 3: Implement subprocess calls using absolute `ffprobe`/`ffmpeg`, no shell interpolation, and a TemporaryDirectory under `/Volumes/ORICO/MediaTranscriber/state/tmp`.**
- [ ] **Step 4: Verify with generated fixtures for MP4/MP3/M4A/MOV and assert source bytes are unchanged.**
- [ ] **Step 5: Commit.**

### Task 5: Normalize, glossary, and format Markdown/metadata

**Files:**
- Create: `src/media_transcriber/glossary.py`, `src/media_transcriber/normalize.py`, `src/media_transcriber/formatter.py`, `src/media_transcriber/metadata.py`
- Create: `glossaries/default.txt`, `glossaries/ai.txt`, `glossaries/audit.txt`, `glossaries/accounting.txt`, `glossaries/finance.txt`
- Create: `tests/test_glossary.py`, `tests/test_normalize.py`, `tests/test_formatter.py`, `tests/test_metadata.py`

**Interfaces:**
- `load_glossary(name: str | None, extra_words: list[str]) -> Glossary`
- `normalize_result(raw: object) -> list[Segment]`
- `render_markdown(title: str, segments: list[Segment], options: FormatOptions) -> str`
- `build_metadata(...) -> dict[str, object]`

- [ ] **Step 1: Write failing pure tests for conservative duplicate cleanup, paragraph targets, sparse 5m/10m/15m anchors, no timestamps, front matter, and runtime/model/VAD metadata.**
- [ ] **Step 2: Verify red.**
- [ ] **Step 3: Implement pure transformations without loading Nano.**
- [ ] **Step 4: Verify green and inspect rendered fixtures manually.**
- [ ] **Step 5: Commit.**

### Task 6: Compose the V1.0 pipeline and CLI

**Files:**
- Create: `src/media_transcriber/pipeline.py`, `src/media_transcriber/cli.py`, `src/media_transcriber/__main__.py`
- Modify: `pyproject.toml`, `README.md`, `config.example.yaml`
- Create: `tests/test_pipeline.py`, `tests/test_cli.py`

**Interfaces:**
- `run_transcription(source: Path, settings: Settings, transcriber: NanoTranscriber | None = None) -> RunResult`
- CLI commands: `transcribe`, `doctor`

- [ ] **Step 1: Write failing tests for default output root, existing-output refusal, explicit `--force` replacement of only Markdown/metadata, `--keep-audio`, strict device semantics, and no source mutation.**
- [ ] **Step 2: Verify red.**
- [ ] **Step 3: Implement validate → probe → extract → Nano → normalize → format → temporary files → atomic publish → cleanup.**
- [ ] **Step 4: Add `doctor` checks for tools, package imports, ORICO directories, writable paths, MPS probe, cache/revisions, SQLite readiness, and disk space.**
- [ ] **Step 5: Run full unit suite and CLI help/negative-path checks.**
- [ ] **Step 6: Run 20–30 minute real Chinese/technical course samples and complete the V1.0 acceptance checklist.**
- [ ] **Step 7: Commit V1.0.**

### Task 7: Create the user-level Agent Skill after V1.0 acceptance

**Files:**
- Create: `/Users/sandro/.agents/skills/media-transcriber/SKILL.md`
- Create: `tests/test_skill_contract.py`

**Interfaces:**
- Skill invokes only the verified `media-transcriber doctor` and one-shot `media-transcriber transcribe` CLI; it never provides a model selector or installs dependencies.

- [ ] **Step 1: Write contract tests for absolute input validation, no implicit `--force`, glossary selection, actual-device/report-path reporting, and safe blockers.**
- [ ] **Step 2: Verify red until V1.0 CLI is accepted.**
- [ ] **Step 3: Write the concise user-level SKILL.md at the canonical path.**
- [ ] **Step 4: Verify explicit `$media-transcriber` and natural-language audit requests against a controlled fixture; ensure no source mutation.**
- [ ] **Step 5: Commit the Skill separately if the user wants it versioned.**

### Task 8: Implement V1.1 watcher, SQLite recovery, and launchd design

**Files:**
- Create: `src/media_transcriber/watcher.py`, `src/media_transcriber/state.py`, `src/media_transcriber/launchagent.py`
- Modify: `src/media_transcriber/cli.py`, `config.example.yaml`, `README.md`
- Create: `tests/test_state.py`, `tests/test_watcher.py`, `tests/test_recovery.py`, `tests/test_launchagent.py`

**Interfaces:**
- `JobStore` backed by `sqlite3` with statuses `pending|processing|success|failed`
- `watch_inbox(settings: Settings) -> None`
- `build_launch_agent() -> str`

- [ ] **Step 1: Write failing tests for 15-second stability, serial claims, same-volume moves, atomic error files, success ordering, stale recovery, retry/status, and ORICO-unmounted safe exit.**
- [ ] **Step 2: Verify red.**
- [ ] **Step 3: Implement SQLite schema, one-job worker, recovery reconciliation, and bounded logging.**
- [ ] **Step 4: Implement `watch`, `retry`, and `status`; never alter the ASR adapter.**
- [ ] **Step 5: Generate and lint the LaunchAgent plist with `/opt/homebrew/bin/uv`, absolute working directory, `StartInterval=30`, `ThrottleInterval=30`, and internal log paths.**
- [ ] **Step 6: Run V1.0 regression plus V1.1 tests and a mount-missing simulation.**
- [ ] **Step 7: Commit V1.1.**

## Verification Checklist

- `uv run pytest -q` is green.
- No `~/Projects/media-transcriber` path remains in project files.
- `media-transcriber doctor` reports actual tool, model/VAD revision, hub, ORICO, and writable-path status.
- Real smoke test proves requested/actual MPS semantics before watcher work.
- Source media hashes remain unchanged in all tests.
- Published output contains exactly Markdown and `metadata.yaml`; interrupted writes do not look successful.

