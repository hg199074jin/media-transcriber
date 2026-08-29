# Media Transcriber

> **Drop media in. Get clean Markdown out. Locally.**  
> 把中文课程音视频转换成适合 AI、知识库和后续长文档处理的结构化 Markdown。

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![FunASR](https://img.shields.io/badge/ASR-Fun--ASR--Nano--2512-brightgreen.svg)](https://github.com/modelscope/FunASR)
[![Apple Silicon](https://img.shields.io/badge/macOS-Apple%20Silicon-lightgrey.svg)](#当前平台边界)
[![Local First](https://img.shields.io/badge/processing-local--first-brightgreen.svg)](#隐私与数据边界)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

`media-transcriber` 是一个面向本地知识处理工作流的媒体转写流水线。它把 MP4、MOV、MKV、AVI、MP3、M4A、WAV、FLAC、AAC 等课程音视频，经过 **FFmpeg → FSMN-VAD → Fun-ASR-Nano-2512 → 文本规整 → Markdown + metadata**，变成可以继续交给 Agent、知识库或 [`docchunk`](https://github.com/hg199074jin/docchunk) 的文本资产。

它不仅支持一次性 CLI 转写，还提供长期运行的 **Inbox 自动处理模式**：把媒体文件放进目录，程序自动串行转写、记录任务状态、失败可重试、成功后归档。

## 30 秒看懂

```mermaid
flowchart LR
    A[MP4 / MP3 / M4A / WAV / ...] --> B[FFmpeg]
    B --> C[FSMN-VAD]
    C --> D[Fun-ASR-Nano-2512]
    D --> E[Normalize + Paragraphs + Timestamps]
    E --> F[Clean Markdown]
    E --> G[metadata.yaml]
    F --> H[AI / Knowledge Base / docchunk]
```

Inbox 模式：

```mermaid
flowchart LR
    I[inbox/] --> P[processing/]
    P --> T[Transcribe serially]
    T -->|success| S[processed/]
    T -->|failed| F[failed/]
    T --> O[output/课程名/]
    F --> R[retry]
    R --> I
```

## 为什么不是普通“音频转文字脚本”

- **固定主模型**：当前只使用 `FunAudioLLM/Fun-ASR-Nano-2512`，不维护多模型 fallback。
- **长媒体友好**：使用 `fsmn-vad` 做语音切分，再交给 Nano 推理。
- **Markdown 优先**：按段落整理文本，可按 5 / 10 / 15 分钟插入时间锚点。
- **术语增强**：支持 glossary 和临时 `--hotword`，适合 AI、财会、审计、技术课程中的专有名词。
- **运行可追踪**：同时生成 `metadata.yaml`，记录模型、设备、媒体信息、语言和词表等运行证据。
- **本地优先**：主转写链路在本机运行，不需要把课程发送给在线 LLM。
- **安全覆盖**：默认不覆盖既有输出，只有显式 `--force` 才替换受管理产物；源媒体永不修改。
- **Inbox 自动化**：单实例、串行处理、SQLite 状态、失败重试、中断恢复与归档。
- **Apple Silicon**：`--device auto` 优先使用 MPS；也支持显式 `mps` / `cpu`。

## 和常见转写方式的区别

| 维度 | 临时 ASR 脚本 / GUI | `media-transcriber` |
| --- | --- | --- |
| 输入 | 单个文件 | 单文件 + Inbox |
| 输出 | TXT / 字幕为主 | AI-ready Markdown + metadata |
| 术语 | 通常较弱 | glossary + hotword |
| 长期运行 | 通常手工 | Watcher / LaunchAgent 设计 |
| 任务状态 | 无或不可见 | SQLite pending / processing / success / failed |
| 失败恢复 | 手工重跑 | `retry JOB_ID` / `retry --all-failed` |
| 文件安全 | 取决于工具 | 不改源文件，默认不覆盖结果 |
| 设备证据 | 通常不记录 | metadata 记录 requested / actual device |
| 后续 AI 流程 | 自行整理 | 可直接交给 Agent / docchunk |

## 适合什么场景

- 批量把中文课程视频变成 Markdown；
- 把会议录音、讲座、访谈、培训录音转成可继续总结和检索的文本；
- 给 Codex、Claude Code、知识蒸馏 Skill 准备原始文字材料；
- 在 Mac mini / Apple Silicon 工作台上长期运行一个媒体 Inbox；
- 对敏感课程或内部资料，希望尽量在本地完成语音识别；
- 转写后继续处理超长文本，并接入 [`docchunk`](https://github.com/hg199074jin/docchunk)。

## 当前模型栈

```text
FunAudioLLM/Fun-ASR-Nano-2512
            +
          fsmn-vad
```

默认配置见 [`config.example.yaml`](config.example.yaml)。

项目已经完成真实 Nano smoke test：2026-08-30 使用 120 秒中文音频，在 Apple Silicon 上分别测试 `--device auto` 与严格 `--device mps`；两种模式均完成 Nano + FSMN-VAD 推理，`auto` 实际记录为 `mps`。运行证据见 [`docs/runtime/nano-smoke-test.md`](docs/runtime/nano-smoke-test.md)。

## 支持格式

**视频**：MP4、MOV、MKV、AVI  
**音频**：MP3、M4A、WAV、FLAC、AAC

媒体首先由 FFmpeg 提取/标准化音频，再进入 ASR 流程。

## 安装

当前推荐环境：

- macOS / Apple Silicon
- Python 3.12
- `uv`
- FFmpeg
- ORICO 卷挂载到 `/Volumes/ORICO`

> 当前版本仍然是面向固定 Mac 工作台的 V1，不是通用跨平台发行版。详见 [当前平台边界](#当前平台边界)。

```bash
git clone https://github.com/hg199074jin/media-transcriber.git
cd media-transcriber
brew install ffmpeg
uv sync
uv run media-transcriber doctor
```

`doctor` 会检查 ORICO、Python、uv、FFmpeg、ffprobe、PyTorch、MPS、FunASR、Nano/VAD 模型缓存、SQLite、目录可写性和磁盘空间。

## 一次性转写

最小命令：

```bash
uv run media-transcriber transcribe "/绝对路径/课程.mp4"
```

推荐：

```bash
uv run media-transcriber doctor
uv run media-transcriber transcribe "/绝对路径/课程.mp4" --device auto
```

带术语表：

```bash
uv run media-transcriber transcribe "/绝对路径/AI课程.mp4" \
  --glossary ai \
  --device auto
```

临时 Hotwords：

```bash
uv run media-transcriber transcribe "/绝对路径/课程.mp4" \
  --hotword Codex \
  --hotword Claude \
  --hotword MCP
```

时间锚点：

```bash
uv run media-transcriber transcribe "/绝对路径/课程.mp4" --timestamp 5m
```

支持 `none / 5m / 10m / 15m`。

强制 MPS：

```bash
uv run media-transcriber transcribe "/绝对路径/课程.mp4" --device mps
```

`--device auto` 优先尝试 MPS，并在 `metadata.yaml` 中记录实际设备；显式 `--device mps` 如果不可用会失败，而不是静默退回 CPU。

默认不覆盖已有结果。如果确实需要替换：

```bash
uv run media-transcriber transcribe "/绝对路径/课程.mp4" --force
```

`--force` 通过 staging + 目录交换替换受管理的 Markdown 与 metadata；源媒体不会被修改。

## 输出结构

```text
/Volumes/ORICO/MediaTranscriber/output/<课程名>/
├── <课程名>.md
└── metadata.yaml
```

Markdown 用于后续阅读、总结、切片和知识蒸馏；metadata 用于记录这份文本如何产生。

## Inbox 自动处理

```text
/Volumes/ORICO/MediaTranscriber/
├── inbox/
├── processing/
├── processed/
├── failed/
├── output/
└── state/
    ├── jobs.sqlite
    └── tmp/
```

启动：

```bash
uv run media-transcriber watch
```

流程：

1. 文件进入 `inbox/`；
2. 等待大小和修改时间稳定；
3. 原子移动到 `processing/`；
4. 全局串行转写；
5. 成功结果写入 `output/<课程名>/`；
6. 原媒体归档至 `processed/`；
7. 失败媒体进入 `failed/` 并记录错误；
8. SQLite 保存状态，供 `status` / `retry` 使用。

查看状态：

```bash
uv run media-transcriber status
```

重试：

```bash
uv run media-transcriber retry 12
uv run media-transcriber retry --all-failed
```

## 配置

```bash
cp config.example.yaml config.yaml
```

```yaml
model:
  name: FunAudioLLM/Fun-ASR-Nano-2512
  hub: ms
  revision: master
  language: 中文
  device: auto
  itn: true

vad:
  model: fsmn-vad
  revision: master
  max_single_segment_time_ms: 30000

output:
  root: /Volumes/ORICO/MediaTranscriber/output
  temp_root: /Volumes/ORICO/MediaTranscriber/state/tmp
  timestamp: 10m
  paragraph_target_chars: 500
  paragraph_max_chars: 800
```

使用配置：

```bash
uv run media-transcriber transcribe "/绝对路径/课程.mp4" --config config.yaml
uv run media-transcriber watch --config config.yaml
```

## Glossary / 专业术语

仓库内置 `ai`、`audit`、`accounting`、`finance` 等示例术语表，位于：

```text
glossaries/
```

例如：

```bash
uv run media-transcriber transcribe course.mp4 --glossary ai
```

适合处理模型名、产品名、CPA / 审计 / 财会专业词、公司名、人名和中英混合技术词汇。

## 与 docchunk 串联

```text
课程视频 / 音频
      ↓ media-transcriber
Clean Markdown
      ↓ docchunk
Verifiable Atomic Chunks
      ↓
Reading Batches
      ↓
Agent / Skill
      ↓
总结 / 蒸馏 / 知识沉淀
```

两个项目职责分开：`media-transcriber` 解决“媒体怎么可靠变成文字”，`docchunk` 解决“长文字怎么让 Agent 完整读取并验证覆盖”。

## 隐私与数据边界

- 源媒体不会被修改；
- 临时音频默认在处理结束后删除，只有显式 `--keep-audio` 才保留；
- 当前 ASR 主路径使用本地 FunASR / PyTorch 模型；
- 工具本身不把转写文本发送给 LLM API；
- ModelScope / Hugging Face 依赖在首次获取模型或依赖时可能访问对应服务；
- 正式输出当前要求写在 `/Volumes/ORICO` 下。

对于内部会议、付费课程或其他受版权/保密约束的内容，请确保你拥有合法处理和保存这些媒体的权限。

## 当前平台边界

V1 针对固定 Mac mini 工作台实现和验证，因此仍存在机器绑定：

- `/Volumes/ORICO/MediaTranscriber` 数据根目录；
- `/Volumes/ORICO/Projects/media-transcriber` 项目默认位置；
- `/opt/homebrew/bin/ffmpeg` / `ffprobe`；
- 本机 ModelScope cache 检查；
- 固定 LaunchAgent 路径。

因此当前仓库适合复现同类 macOS / Apple Silicon 工作台，但还不是“任何电脑 clone 后立即运行”的跨平台工具。

通用化 Roadmap 见 [Issue #1](https://github.com/hg199074jin/media-transcriber/issues/1)。

## 开发与验证

```bash
uv run pytest -q
```

真实模型 smoke test：

```bash
uv run python scripts/nano_smoke_test.py "/absolute/path/to/short-chinese-audio.wav" --device auto
uv run python scripts/nano_smoke_test.py "/absolute/path/to/short-chinese-audio.wav" --device mps
```

运行记录：[`docs/runtime/nano-smoke-test.md`](docs/runtime/nano-smoke-test.md)。

## 项目状态

当前包版本：**0.1.0**。

- [x] Fun-ASR-Nano-2512 主转写链路
- [x] FSMN-VAD
- [x] Markdown + metadata
- [x] glossary / hotword
- [x] MPS / CPU
- [x] Inbox Watcher
- [x] SQLite 任务状态
- [x] retry / recovery
- [x] 真实 Nano smoke test
- [x] MIT License
- [ ] 路径配置化 / 去机器绑定
- [ ] 通用 LaunchAgent 安装器
- [ ] PyPI / 简化安装
- [ ] 更多真实中文课程基准
- [ ] Linux / Windows 验证

## 参与项目

欢迎真实中文课程识别质量、中英混合术语、超长媒体稳定性、MPS / CPU、Watcher 恢复与跨平台迁移方面的 Issue / PR。

详见 [CONTRIBUTING.md](CONTRIBUTING.md)。发布素材见 [`docs/launch-kit.md`](docs/launch-kit.md)。

## License

[MIT](LICENSE)
