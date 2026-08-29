# Media Transcriber

将 MP4、MOV、MKV、AVI、MP3、M4A、WAV、FLAC、AAC 中的中文课程转成适合后续知识处理的 Markdown。

当前实现固定使用 `FunAudioLLM/Fun-ASR-Nano-2512` 与 `fsmn-vad`，默认输出到：

`/Volumes/ORICO/MediaTranscriber/output/<课程名>/`

## 一次性转写

```bash
uv run media-transcriber doctor
uv run media-transcriber transcribe "/绝对路径/课程.mp4" --glossary ai --device auto
```

`--device auto` 会优先尝试 MPS，并在 `metadata.yaml` 中记录实际设备；`--device mps` 在实际推理未使用 MPS 时失败。MPS 是 `doctor` 的能力信息而不是 CPU 模式的阻断项。默认不会覆盖已有输出，只有明确传入 `--force` 才会通过目录交换一起替换 Markdown 与 metadata，源媒体始终不变。`--output` 与临时音频目录必须位于已挂载的 ORICO 卷内。

## Inbox 自动处理

`watch` 通过单实例锁保持全局串行；中断的 `processing` 任务会在下次启动时重新排队，已完整发布的结果会完成归档。失败文件保存在 `failed/`，可显式移回 inbox：

```bash
uv run media-transcriber retry JOB_ID
uv run media-transcriber retry --all-failed
uv run media-transcriber status
```

归档遇到同名原媒体会生成不覆盖的文件名，绝不替换既有原件。运行期 warning 写入并轮转 `~/Library/Logs/media-transcriber/watcher.log`；LaunchAgent 的标准流丢弃，避免无上限日志文件。

## 开发检查

```bash
uv run pytest -q
```

真实 Nano smoke test 的运行记录位于 `docs/runtime/nano-smoke-test.md`。Watcher、LaunchAgent 和用户级 Agent Skill 只有在 V1.0 全部验收通过后才启用。
