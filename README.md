# Media Transcriber

将 MP4、MOV、MP3、M4A 中的中文课程转成适合后续知识处理的 Markdown。

当前实现固定使用 `FunAudioLLM/Fun-ASR-Nano-2512` 与 `fsmn-vad`，默认输出到：

`/Volumes/ORICO/MediaTranscriber/output/<课程名>/`

## 一次性转写

```bash
uv run media-transcriber doctor
uv run media-transcriber transcribe "/绝对路径/课程.mp4" --glossary ai --device auto
```

`--device auto` 会优先尝试 MPS，并在 `metadata.yaml` 中记录实际设备；`--device mps` 在实际推理未使用 MPS 时失败。默认不会覆盖已有输出，只有明确传入 `--force` 才会替换 Markdown 与 metadata，源媒体始终不变。

## 开发检查

```bash
uv run pytest -q
```

真实 Nano smoke test 的运行记录位于 `docs/runtime/nano-smoke-test.md`。Watcher、LaunchAgent 和用户级 Agent Skill 只有在 V1.0 全部验收通过后才启用。
