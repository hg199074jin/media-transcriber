# Contributing to media-transcriber

感谢你愿意帮助改进 `media-transcriber`。

这个项目当前最需要的不是更多模型，而是 **真实中文长媒体场景的稳定性、可复现性和可迁移性反馈**。

## 当前设计原则

提交改动前，请先理解这些边界：

1. **单主模型**：当前只支持 `FunAudioLLM/Fun-ASR-Nano-2512`，不新增自动模型 fallback。
2. **源媒体不可破坏**：任何流程都不能覆盖、截断或原地修改输入媒体。
3. **默认不覆盖输出**：替换已有结果必须显式 `--force`，并保留原子发布语义。
4. **串行优先**：Watcher 默认全局串行，优先稳定性和可恢复性，而不是吞吐量。
5. **运行证据要留下**：模型、设备、输入信息和关键配置应进入 metadata 或可审计日志。
6. **机器绑定是已知限制**：当前 V1 面向固定 macOS / Apple Silicon + ORICO 工作台。通用化改造应逐项去除硬编码，而不是加入更多隐藏 fallback。

## 最有价值的 Issue

### 1. 转写质量问题

请尽量提供：

- 媒体类型；
- 总时长；
- 语言情况（纯中文 / 中英混合 / 方言等）；
- `--device`；
- glossary / hotword 是否启用；
- 错误文本片段；
- 你认为正确的文本；
- 是否能够提供一小段可公开的最小复现音频。

不要上传你无权公开的课程、会议或内部录音。

### 2. 稳定性问题

例如：

- 超长视频失败；
- MPS / CPU 行为不一致；
- FFmpeg / ffprobe 失败；
- Watcher 中断后恢复异常；
- 文件被错误归档；
- `retry` 状态不正确；
- staging / `--force` 边界问题。

请附上完整命令、错误信息和环境信息。

### 3. 平台迁移

特别欢迎帮助逐步去除：

- `/Volumes/ORICO`；
- `/opt/homebrew/bin/ffmpeg`；
- `/opt/homebrew/bin/ffprobe`；
- `/Users/sandro/...` ModelScope cache；
- 固定 LaunchAgent 工作目录。

理想的迁移 PR 应保持当前 Mac 工作台行为不回退，同时让路径可配置、可探测、可测试。

## 开发环境

```bash
git clone https://github.com/hg199074jin/media-transcriber.git
cd media-transcriber
uv sync
```

运行测试：

```bash
uv run pytest -q
```

真实模型 smoke test 需要本机模型环境：

```bash
uv run python scripts/nano_smoke_test.py "/absolute/path/to/short-chinese-audio.wav" --device auto
uv run python scripts/nano_smoke_test.py "/absolute/path/to/short-chinese-audio.wav" --device mps
```

真实运行证据格式参考：

[`docs/runtime/nano-smoke-test.md`](docs/runtime/nano-smoke-test.md)

## Pull Request 建议

一个 PR 尽量只解决一个问题。

请说明：

- 问题是什么；
- 如何复现；
- 为什么采用这个方案；
- 是否改变输入/输出契约；
- 是否改变 metadata；
- 是否改变 Watcher 状态机；
- 运行了哪些测试；
- 如果是 ASR 行为变化，是否做了真实媒体验证。

不要在没有真实需求的情况下加入：

- 第二套 ASR 主模型；
- 自动云端 fallback；
- 并发 Worker；
- 不透明的文本“AI 润色”；
- 会让原始转写证据不可追踪的后处理。

## 隐私与版权

Issue 和 PR 中请勿提交：

- 未获授权的付费课程；
- 内部会议原始录音；
- 含个人敏感信息的媒体；
- 大模型权重或其他不适合进入 Git 的大文件。

如果问题只能在私有媒体上复现，请优先描述现象，并尝试制作最小合成或脱敏样例。
