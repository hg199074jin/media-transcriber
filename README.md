# Media Transcriber

> **Drop media in. Get clean Markdown out. Locally.**  
> 把中文课程音视频转换成适合 AI、知识库和后续长文档处理的结构化 Markdown。

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![FunASR](https://img.shields.io/badge/ASR-Fun--ASR--Nano--2512-brightgreen.svg)](https://github.com/modelscope/FunASR)
[![Apple Silicon](https://img.shields.io/badge/macOS-Apple%20Silicon-lightgrey.svg)](#当前平台边界)
[![Local First](https://img.shields.io/badge/processing-local--first-brightgreen.svg)](#隐私与数据边界)

`media-transcriber` 是一个面向本地知识处理工作流的媒体转写流水线。它把 MP4、MOV、MKV、AVI、MP3、M4A、WAV、FLAC、AAC 等课程音视频，经过 **FFmpeg → VAD → Fun-ASR-Nano-2512 → 文本规整 → Markdown + metadata**，变成可以继续交给 Agent、知识库或 [`docchunk`](https://github.com/hg199074jin/docchunk) 的文本资产。

它不仅支持一次性 CLI 转写，还提供一个长期运行的 **Inbox 自动处理模式**：把媒体文件丢进目录，程序自动串行处理、记录任务状态、失败可重试、成功后归档。

## 30 秒看懂

```mermaid
flowchart LR
    A[MP4 / MP3 / M4A / WAV / ...] --> B[FFmpeg audio extraction]
    B --> C[FSMN-VAD]
    C --> D[Fun-ASR-Nano-2512]
    D --> E[Normalize + Paragraphs + Timestamps]
    E --> F[Clean Markdown]
    E --> G[metadata.yaml]
    F --> H[AI / Knowledge Base / docchunk]
```

如果开启 Inbox 自动处理：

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

`media-transcriber` 的目标不是只输出一大段纯文本，而是建立一个可长期运行、可追踪、适合继续交给 AI 的本地媒体入口。

- **固定主模型**：当前只使用 `FunAudioLLM/Fun-ASR-Nano-2512`，不维护多模型 fallback 逻辑。
- **长媒体友好**：使用 `fsmn-vad` 做语音切分，再交给 Nano 推理。
- **Markdown 优先**：按段落整理文本，可按 5 / 10 / 15 分钟插入时间锚点。
- **术语增强**：支持 glossary 和临时 `--hotword`，适合 AI、财会、审计、技术课程中的专有名词。
- **运行可追踪**：每次结果同时生成 `metadata.yaml`，记录模型、设备、媒体信息、语言、词表等运行证据。
- **本地优先**：转写流程本身不需要把课程上传给在线 LLM。
- **安全覆盖**：默认不覆盖既有输出，只有显式 `--force` 才替换受管理产物；源媒体永不修改。
- **Inbox 自动化**：单实例、串行处理、SQLite 任务状态、失败重试、恢复与归档。
- **Apple Silicon**：`--device auto` 优先使用 MPS；也支持显式 `mps` / `cpu`。

## 和常见转写方式的区别

| 维度 | 临时 ASR 脚本 / GUI 转写 | `media-transcriber` |
| --- | --- | --- |
| 输入 | 单个文件 | 单文件 + Inbox 批量入口 |
| 输出 | TXT / 字幕为主 | 面向知识处理的 Markdown + metadata |
| 术语 | 通常弱 | glossary + hotword |
| 长期运行 | 通常手工 | Watcher + LaunchAgent 设计 |
| 任务状态 | 无或不可见 | SQLite pending / processing / success / failed |
| 失败恢复 | 重新手工跑 | `retry JOB_ID` / `retry --all-failed` |
| 文件安全 | 取决于工具 | 不改源文件，默认不覆盖结果 |
| 设备证据 | 通常不记录 | metadata 记录 requested / actual device |
| 后续 AI 流程 | 自己整理 | Markdown 可直接交给 Agent / docchunk |

## 适合什么场景

- 把几十节中文课程视频批量变成 Markdown；
- 把会议录音、讲座、访谈、培训录音变成后续可检索/总结的文本；
- 给 Codex、Claude Code、知识蒸馏 Skill 准备稳定的原始文字材料；
- 在 Mac mini / Apple Silicon 工作台上长期运行一个“媒体 Inbox”；
- 对敏感课程或内部资料，希望尽量在本地完成语音识别；
- 转写后还要继续处理超长文本，可直接接 [`docchunk`](https://github.com/hg199074jin/docchunk)。

## 当前模型栈

当前实现有意保持简单，只支持一套主路径：

```text
FunAudioLLM/Fun-ASR-Nano-2512
            +
          fsmn-vad
```

默认配置见 [`config.example.yaml`](config.example.yaml)。

项目已经完成过真实 Nano smoke test：2026-08-30 使用 120 秒中文音频，在 Apple Silicon 上分别测试 `--device auto` 与严格 `--device mps`；两种模式均完成 Nano + FSMN-VAD 推理，`auto` 实际记录为 `mps`。完整运行环境记录见 [`docs/runtime/nano-smoke-test.md`](docs/runtime/nano-smoke-test.md)。

## 支持格式

### 视频

- MP4
- MOV
- MKV
- AVI

### 音频

- MP3
- M4A
- WAV
- FLAC
- AAC

媒体首先由 FFmpeg 提取/标准化音频，再进入 ASR 流程。

## 安装

### 当前推荐环境

- macOS
- Apple Silicon（M 系列）
- Python 3.12
- `uv`
- FFmpeg
- 外接 ORICO 卷挂载到 `/Volumes/ORICO`

> 当前版本仍然是为一台固定 Mac 工作台设计的 V1，不是通用跨平台发行版。具体限制见 [当前平台边界](#当前平台边界)。

### 1. 克隆仓库

```bash
git clone https://github.com/hg199074jin/media-transcriber.git
cd media-transcriber
```

### 2. 安装 FFmpeg

```bash
brew install ffmpeg
```

### 3. 安装 Python 依赖

```bash
uv sync
```

### 4. 运行环境检查

```bash
uv run media-transcriber doctor
```

`doctor` 会检查 ORICO、Python 3.12、uv、FFmpeg、ffprobe、PyTorch、MPS、FunASR、Nano/VAD 模型缓存、SQLite、目录可写性和磁盘空间。

## 一次性转写

最小命令：

```bash
uv run media-transcriber transcribe "/绝对路径/课程.mp4"
```

推荐先跑：

```bash
uv run media-transcriber doctor
uv run media-transcriber transcribe "/绝对路径/课程.mp4" --device auto
```

### 带术语表

```bash
uv run media-transcriber transcribe "/绝对路径/AI课程.mp4" \
  --glossary ai \
  --device auto
```

### 临时 Hotwords

```bash
uv run media-transcriber transcribe "/绝对路径/课程.mp4" \
  --hotword Codex \
  --hotword Claude \
  --hotword MCP
```

### 修改时间锚点

```bash
uv run media-transcriber transcribe "/绝对路径/课程.mp4" --timestamp 5m
```

支持：

```text
none / 5m / 10m / 15m
```

### 强制使用 MPS

```bash
uv run media-transcriber transcribe "/绝对路径/课程.mp4" --device mps
```

`--device auto` 会优先尝试 MPS，并在 `metadata.yaml` 中记录实际设备；`--device mps` 如果实际无法使用 MPS，会直接失败，而不是静默退回 CPU。

### 覆盖已有结果

默认不会覆盖：

```bash
uv run media-transcriber transcribe "/绝对路径/课程.mp4"
```

如果输出目录已经存在，会要求你显式：

```bash
uv run media-transcriber transcribe "/绝对路径/课程.mp4" --force
```

`--force` 通过 staging + 目录交换替换受管理的 Markdown 与 metadata；源媒体不会被改动。

## 输出结构

默认：

```text
/Volumes/ORICO/MediaTranscriber/output/<课程名>/
├── <课程名>.md
└── metadata.yaml
```

例如：

```text
output/
└── Agent课程01/
    ├── Agent课程01.md
    └── metadata.yaml
```

Markdown 用于后续阅读、总结、切片和知识蒸馏；metadata 用于记录这份文本是如何产生的。

## Inbox 自动处理

这是 `media-transcriber` 和单次 ASR 脚本最重要的区别之一。

目录结构：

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

工作方式：

1. 把媒体文件放入 `inbox/`；
2. 等待文件大小和修改时间稳定，避免复制一半就开始识别；
3. 原子移动到 `processing/`；
4. 全局串行执行转写，避免同时跑多个大模型任务争抢内存；
5. 成功结果写入 `output/<课程名>/`；
6. 原媒体归档到 `processed/`；
7. 失败原媒体移动到 `failed/` 并记录错误；
8. SQLite 保存任务状态，供 `status` / `retry` 使用。

### 看任务状态

```bash
uv run media-transcriber status
```

状态：

```text
pending
processing
success
failed
```

同时会显示当前 active job。

### 重试失败任务

单个：

```bash
uv run media-transcriber retry 12
```

全部失败任务：

```bash
uv run media-transcriber retry --all-failed
```

归档时如果遇到同名原媒体，会生成不覆盖的目标文件名，不替换既有原件。

## 配置文件

复制示例：

```bash
cp config.example.yaml config.yaml
```

核心配置：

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

使用：

```bash
uv run media-transcriber transcribe "/绝对路径/课程.mp4" --config config.yaml
uv run media-transcriber watch --config config.yaml
```

## Glossary / 专业术语

术语表放在：

```text
glossaries/
```

例如可以维护：

```text
glossaries/ai.txt
glossaries/audit.txt
glossaries/finance.txt
```

然后：

```bash
uv run media-transcriber transcribe course.mp4 --glossary ai
```

适合处理：

- AI 产品名、模型名、框架名；
- CPA / 审计 / 财会专业术语；
- 公司名、人名、课程专有词；
- 中英混合技术词汇。

临时少量词汇则直接使用多个 `--hotword`。

## 与 docchunk 串联

`media-transcriber` 负责：

```text
Audio / Video
      ↓
Clean Markdown
```

[`docchunk`](https://github.com/hg199074jin/docchunk) 负责：

```text
Long Markdown / PDF / DOCX
      ↓
Verifiable Atomic Chunks
      ↓
Reading Batches
      ↓
AI Agent
```

因此一整套课程可以形成：

```text
课程视频
  ↓ media-transcriber
课程 Markdown
  ↓ docchunk
可验证长文档 Corpus
  ↓ Agent / Skill
总结 / 蒸馏 / 知识沉淀
```

两个项目职责分开：一个解决“媒体怎么可靠变成文字”，一个解决“长文字怎么让 Agent 完整读取”。

## 隐私与数据边界

- 源媒体不会被 `media-transcriber` 修改；
- 临时音频默认在处理结束后删除，只有显式 `--keep-audio` 才保留；
- 当前 ASR 主路径使用本地运行的 FunASR / PyTorch 模型；
- 工具本身不把转写文本发送给 LLM API；
- ModelScope / Hugging Face 依赖在首次获取模型或依赖时可能访问对应模型/包服务；
- 所有正式输出当前要求写在 `/Volumes/ORICO` 下。

对于内部会议、付费课程或其他受版权/保密约束的内容，请确保你拥有合法处理和保存这些媒体的权限。

## 当前平台边界

这是当前版本最需要明确的限制。

V1 是针对固定的 Mac mini 工作台实现和验证的，因此代码里仍存在机器绑定约束，包括：

- 数据根目录固定为 `/Volumes/ORICO/MediaTranscriber`；
- 项目默认位置按 `/Volumes/ORICO/Projects/media-transcriber` 设计；
- `doctor` 当前按 Homebrew Apple Silicon 常见路径检查 `/opt/homebrew/bin/ffmpeg` 和 `ffprobe`；
- 模型缓存检查目前使用本机 ModelScope cache 路径；
- LaunchAgent 模板仍包含本机路径。

这意味着：**现在的仓库适合复现同类 macOS / Apple Silicon 工作台，而还不是“clone 后任何电脑都能直接运行”的跨平台工具。**

后续如果要做通用发行版，优先级最高的工程改造应该是：

1. 把数据根目录、代码目录、FFmpeg 路径和模型 cache 全部配置化；
2. 自动探测 `ffmpeg` / `ffprobe` / Homebrew；
3. 生成而不是硬编码 LaunchAgent；
4. 加 Linux / Windows CPU 或 CUDA 验证；
5. 再考虑 PyPI / 一键安装。

## 开发与验证

```bash
uv run pytest -q
```

真实 Nano smoke test：

```bash
uv run python scripts/nano_smoke_test.py "/absolute/path/to/short-chinese-audio.wav" --device auto
uv run python scripts/nano_smoke_test.py "/absolute/path/to/short-chinese-audio.wav" --device mps
```

运行记录：[`docs/runtime/nano-smoke-test.md`](docs/runtime/nano-smoke-test.md)。

## 项目状态

当前包版本：**0.1.0**。

当前重点：

- [x] Fun-ASR-Nano-2512 主转写链路
- [x] FSMN-VAD
- [x] Markdown + metadata 输出
- [x] glossary / hotword
- [x] MPS / CPU 设备解析
- [x] Inbox Watcher
- [x] SQLite 任务状态
- [x] retry / recovery
- [x] 真实 Nano smoke test
- [ ] 路径配置化 / 去机器绑定
- [ ] 通用 LaunchAgent 安装器
- [ ] PyPI / 简化安装
- [ ] 更多真实中文课程基准
- [ ] Linux / Windows 验证

## 参与项目

如果你正在处理中文课程、长音视频、Apple Silicon 本地 ASR 或 Agent 知识工作流，最有价值的反馈包括：

- 某类真实课程识别质量差；
- 中英混合术语错误；
- 超长媒体内存或稳定性问题；
- MPS / CPU 行为差异；
- Watcher 恢复、归档、重试边界；
- 希望迁移到非 ORICO / Linux / Windows 环境。

请参阅 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 发布与传播资料

项目定位、Demo 脚本和社区首发文案见 [`docs/launch-kit.md`](docs/launch-kit.md)。

## License

**尚未声明许可证。** 代码公开并不自动授予复制、修改和再分发权利。正式作为开源项目推广前，请明确选择并添加许可证（例如 MIT 或 Apache-2.0）。
