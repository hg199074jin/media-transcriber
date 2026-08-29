# Nano Smoke Test Record

The first real run was completed on 2026-08-30 using a 120-second Chinese demo clip (the media remains outside this repository). Both `--device auto` and strict `--device mps` completed Nano + FSMN-VAD inference; `auto` recorded actual `mps`.

Resolved run record:

```yaml
input_duration_seconds: 119.999813
python: 3.12.14
torch: 2.13.0
torchaudio: 2.11.0
funasr: 1.4.7
modelscope: 1.39.1
tiktoken: 0.14.0
huggingface_hub: 1.29.0
funasr_source: pypi
hub: ms
model_revision: master
vad_model_revision: master
nano_cache: /Users/sandro/.cache/modelscope/models/FunAudioLLM--Fun-ASR-Nano-2512/snapshots/master
vad_cache: /Users/sandro/.cache/modelscope/models/iic--speech_fsmn_vad_zh-cn-16k-common-pytorch/snapshots/master
auto_device_requested: auto
auto_device_actual: mps
strict_mps: passed
transcript_evidence: "首先，我们需要在这里创建一个团队……"
```

The ModelScope cache exposes the resolved snapshot as `master`; this is the revision recorded for this run. Before production rollout, re-run the smoke test and replace this record if the hub provides a more immutable revision identifier.

Required evidence after the first successful run:

- input path and duration (do not commit the media itself)
- exact Python, torch, torchaudio, FunASR, ModelScope, tiktoken, and huggingface-hub versions
- FunASR source (PyPI version or pinned Git commit)
- Nano and FSMN-VAD hub, revision, and resolved local paths
- requested and actual device, including explicit MPS result
- a short redacted transcript excerpt sufficient to prove Chinese speech was recognized

Run:

```bash
uv run python scripts/nano_smoke_test.py "/absolute/path/to/short-chinese-audio.wav" --device auto
uv run python scripts/nano_smoke_test.py "/absolute/path/to/short-chinese-audio.wav" --device mps
```

Do not mark V1.0 or start Watcher work until the real smoke test succeeds.
