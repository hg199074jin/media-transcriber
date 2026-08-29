# media-transcriber Launch Kit

这份文档用于介绍和传播 `media-transcriber`。

GitHub: https://github.com/hg199074jin/media-transcriber

## 1. 一句话定位

### 中文

**media-transcriber：把中文课程音视频在本地自动转成适合 AI 继续处理的 Markdown。**

更短版本：

> 把课程音视频丢进去，自动得到干净 Markdown。

### English

**media-transcriber — Local-first Chinese media transcription into AI-ready Markdown.**

品牌句：

> **Drop media in. Get clean Markdown out. Locally.**

## 2. 核心卖点

对外介绍时优先讲下面六件事，而不是先讲依赖版本：

1. **Local-first** — 中文课程音视频在本地转写，不需要先上传给在线 LLM；
2. **Fun-ASR-Nano-2512** — 固定一套主模型，不做复杂多模型路由；
3. **AI-ready Markdown** — 输出不是一坨 TXT，而是带段落和时间锚点、适合继续处理的 Markdown；
4. **Glossary / hotword** — 对 AI、财会、审计、技术课程中的专有名词更友好；
5. **Inbox automation** — 丢进目录即可串行处理，成功归档、失败可重试；
6. **Runtime evidence** — metadata 记录模型、设备、媒体信息和配置，便于回查。

## 3. 不要怎么介绍

不推荐：

> 我写了一个 FunASR 调用脚本。

这会让项目看起来只是几行模型胶水代码。

也不推荐：

> 一个通用跨平台语音识别框架。

当前版本并不是这个定位，而且仍然强绑定 macOS / Apple Silicon / ORICO 工作台。

推荐：

> 我想把下载的课程、讲座和长录音变成能继续交给 AI 的本地知识资产，但我不想每次手工抽音频、跑 ASR、整理段落、保存运行信息。所以做了 media-transcriber：一次性转写可以直接用，也可以长期跑一个 Inbox，把媒体丢进去后自动串行处理，输出 Markdown + metadata，失败任务可以恢复和重试。

## 4. 60–90 秒 Demo

Demo 只需要证明一个闭环：**视频文件进去，Markdown 出来，然后继续交给 AI。**

### 镜头 1：原始媒体（0–10 秒）

画面：一个中文课程 MP4，例如 1–2 小时。

字幕：

> 一堆课程视频，怎么变成自己的 AI 可读知识库？

### 镜头 2：环境检查（10–20 秒）

```bash
uv run media-transcriber doctor
```

快速展示 FFmpeg、FunASR、Nano、MPS 等检查项。

### 镜头 3：单文件转写（20–40 秒）

```bash
uv run media-transcriber transcribe "课程01.mp4" --glossary ai --device auto
```

显示：

```text
Markdown: .../课程01/课程01.md
Metadata: .../课程01/metadata.yaml
Device: mps
```

### 镜头 4：结果（40–55 秒）

打开 Markdown：

- 中文段落；
- 时间锚点；
- 中英混合术语。

再快速打开 metadata.yaml，突出 model / requested device / actual device。

### 镜头 5：Inbox（55–75 秒）

展示：

```text
inbox/
processing/
processed/
failed/
output/
```

把第二个课程视频拖入 `inbox/`，然后运行：

```bash
uv run media-transcriber watch
```

字幕：

> Drop media in. Get clean Markdown out. Locally.

### 镜头 6：接 docchunk（75–90 秒）

```text
Course video
  ↓ media-transcriber
Markdown
  ↓ docchunk
Agent-readable Corpus
```

结束画面：

> media-transcriber + docchunk
> From media to agent-readable knowledge.

## 5. V2EX 首发稿

### 标题

**[分享创造] media-transcriber：给中文课程做了一个本地“音视频 → AI-ready Markdown”的自动转写流水线**

### 正文

最近我一直在整理下载的课程、讲座和长录音，目标不是单纯拿一份字幕，而是想把这些媒体变成能继续交给 Codex / Claude Code / 知识库处理的 Markdown。

如果只是调用一次 ASR，其实不难。真正烦的是后面的工程问题：

- 每次都要手工抽音频；
- 长视频怎么稳定切语音；
- 中英混合技术词容易识别错；
- 转完以后是一整坨文本，还要整理段落和时间位置；
- 跑完以后不知道实际用了 CPU 还是 MPS；
- 一堆课程要一个一个手工跑；
- 某个任务失败以后还要自己记着重试。

所以做了 `media-transcriber`。

现在固定使用：

```text
FunAudioLLM/Fun-ASR-Nano-2512 + fsmn-vad
```

主要功能：

- MP4 / MOV / MKV / AVI / MP3 / M4A / WAV / FLAC / AAC；
- FFmpeg 抽音频；
- Nano + FSMN-VAD 本地识别；
- glossary / hotword；
- 自动整理为 Markdown，并可插入时间锚点；
- 同时生成 metadata.yaml，记录模型、设备和媒体信息；
- `--device auto` 在 Apple Silicon 上优先 MPS；
- Inbox watcher：媒体丢进目录后串行处理；
- SQLite 保存 pending / processing / success / failed；
- `retry` 可以重新排队失败任务；
- 默认不改源媒体、不覆盖已有结果。

我已经用一段 120 秒真实中文音频做过 Nano + FSMN-VAD smoke test，`auto` 和严格 `mps` 都跑通，并把运行环境记录放在仓库里。

目前需要特别说明：这个 V1 是从我自己的 Mac mini 工作台长出来的，所以还强绑定 `/Volumes/ORICO`、Apple Silicon Homebrew 路径和本机 ModelScope cache。现在我更愿意把这个限制写清楚，而不是宣传成“开箱即用跨平台工具”。下一步会优先把这些路径配置化。

GitHub：
https://github.com/hg199074jin/media-transcriber

如果你也在处理中文课程、会议、访谈或本地 ASR，尤其欢迎反馈真实识别质量和长媒体稳定性问题。

另外我还有一个配套项目 `docchunk`，负责把转写后的长 Markdown 再变成 Agent 可验证完整阅读的 Corpus。两个项目正好组成：

```text
音视频 → Markdown → Agent 可读长文档
```

## 6. Linux.do 首发稿

### 标题

**开源一个本地课程转写流水线：Fun-ASR-Nano-2512 + Inbox 自动处理，输出可继续喂给 Agent 的 Markdown**

### 正文

最近为了整理课程视频，我做了一个本地工具 `media-transcriber`。

它不是为了和完整 ASR 平台竞争，而是解决我自己的一个工作流问题：

> 下载了一堆课程以后，怎么让它们自动变成可以继续交给 Agent / 知识库处理的 Markdown？

当前主路径很简单：

```text
Media
 ↓ FFmpeg
Audio
 ↓ FSMN-VAD
Segments
 ↓ Fun-ASR-Nano-2512
Transcript
 ↓ normalize / paragraph / timestamp
Markdown + metadata.yaml
```

然后又加了一个 Inbox：

```text
inbox → processing → success/failed → archive
```

任务状态放 SQLite，失败可以 `retry`，整个 watcher 故意保持串行，因为在 24GB Apple Silicon 上我更看重稳定性和恢复能力，不想同时跑多个模型任务抢内存。

目前已经有：

- Nano-2512 固定主模型；
- FSMN-VAD；
- glossary / hotword；
- 5/10/15 分钟时间锚点；
- Markdown + metadata；
- MPS / CPU；
- Inbox watcher；
- 状态和重试；
- 源媒体不修改、结果默认不覆盖；
- 120 秒真实中文素材 smoke test。

项目现在最大的缺点也写在 README 里：V1 还是明显的“个人工作台工具”，路径绑定 ORICO 和 Apple Silicon Homebrew。下一步最重要的不是加第二个 ASR 模型，而是把机器绑定去掉。

GitHub：
https://github.com/hg199074jin/media-transcriber

如果大家有特别难识别的中文技术课、中英混合课程、长视频或者 MPS 场景，真实失败案例对我最有帮助。

## 7. 知乎 / 公众号标题池

1. **我不想再手工整理课程视频了，所以给 Mac mini 做了一个本地转写 Inbox**
2. **几百个课程视频，怎么自动变成 AI 能继续读的 Markdown？**
3. **从 MP4 到 Markdown：我给自己的 AI 知识工作流补上了“听课”这一环**
4. **为什么我没有给语音转写工具接 3 个备用模型？**
5. **我把 Mac mini 变成了一个 24 小时本地课程转写机**

推荐文章结构：

```text
1. 我的真实问题：课程很多，但 AI 读不了视频
2. 为什么单次 ASR API / GUI 不够
3. 为什么只选 Fun-ASR-Nano-2512
4. Media → Markdown 的流水线
5. glossary、时间锚点和 metadata
6. 为什么要做 Inbox / retry / recovery
7. 真实 smoke test
8. 当前机器绑定限制
9. media-transcriber → docchunk → Agent
10. GitHub
```

## 8. 小红书短内容

### 标题

**我把 Mac mini 变成了一个“课程自动转文字机器”**

### 正文

我手里经常有很多课程视频。

以前想让 AI 帮我总结，第一步就很麻烦：

视频不能直接长期沉淀进自己的知识库，还要一个一个转文字、整理段落、再保存。

所以我给自己的 Mac mini 写了个本地工具：`media-transcriber`。

现在流程变成：

```text
把课程视频丢进 Inbox
        ↓
Mac mini 自动转写
        ↓
整理成 Markdown
        ↓
再交给 AI / 知识库
```

目前固定用 Fun-ASR-Nano-2512 + FSMN-VAD，在 Apple Silicon 上可以跑 MPS。

我还加了：

- AI / 审计 / 财会专业词表；
- 时间锚点；
- 失败任务重试；
- 自动归档；
- metadata 记录实际模型和设备；
- 默认不修改源视频。

更有意思的是，转完后的 Markdown 还能继续交给我另一个项目 `docchunk`，把整套课程变成 Agent 能按批完整阅读的 Corpus。

最终就是：

**视频 → Markdown → AI 可读知识**

GitHub：
https://github.com/hg199074jin/media-transcriber

## 9. Show HN

### Title

**Show HN: media-transcriber – A local-first media-to-Markdown inbox for AI workflows**

### Body

Hi HN,

I built `media-transcriber` because I had a growing collection of Chinese course videos and wanted a repeatable local pipeline that turns them into Markdown before sending the text into agents or a personal knowledge workflow.

Calling ASR once is the easy part. I wanted the boring operational pieces too: extracting audio, VAD, terminology hints, readable paragraphs, timestamps, runtime metadata, safe output publishing, an inbox, job state, failure recovery, and archival.

The current transcription path is intentionally narrow:

```text
FFmpeg → FSMN-VAD → Fun-ASR-Nano-2512 → normalized Markdown + metadata
```

It supports a one-shot CLI and a serial inbox watcher. Jobs are tracked in SQLite as pending / processing / success / failed, and failed items can be requeued. Source media is never overwritten, and existing managed output is replaced only with an explicit `--force` path using staged publication.

For terminology-heavy Chinese technical courses, it supports reusable glossaries and one-off hotwords. On Apple Silicon, `--device auto` prefers MPS and records the requested and actual device in metadata.

I also committed a real 120-second Chinese smoke-test record for Nano + FSMN-VAD rather than only documenting mocked tests.

One important limitation: this is currently a personal-workstation V1, not a portable release. Several paths are intentionally still bound to my macOS / Apple Silicon / external-volume setup. The next engineering step is removing those machine-specific assumptions, not adding more ASR models.

Repo: https://github.com/hg199074jin/media-transcriber

I also maintain `docchunk`, which consumes the resulting long Markdown and builds verifiable reading batches for agents, so the two tools form a media → text → long-document-agent pipeline.

Feedback on Chinese technical transcription, long-media reliability, Apple Silicon MPS, and portability would be especially useful.

## 10. GitHub About 建议

### Description

```text
Local-first Chinese media transcription pipeline: course audio/video → AI-ready Markdown with Fun-ASR-Nano-2512, glossary, metadata, and inbox automation.
```

### Topics

```text
speech-to-text
asr
funasr
speech-recognition
transcription
chinese-asr
apple-silicon
mps
ffmpeg
markdown
ai-agents
knowledge-base
local-first
python
course-transcription
```

## 11. 第一轮发布顺序

正式发帖前先完成：

1. 选择并添加明确 LICENSE；
2. GitHub About 填 Description + Topics；
3. 录一段 60–90 秒真实 Demo；
4. 最好准备一个自己有权公开的 1–3 分钟中文测试片段和对应输出截图。

然后建议：

```text
Day 1   V2EX
Day 2   Linux.do
Day 3   知乎 / 公众号长文
Day 4   小红书 Demo
Day 5   修第一轮 Issue
Day 6   Show HN
Day 7   根据真实反馈决定是否开始 portability 改造
```

第一阶段不要追求 Star 数量，优先获得：

- 5 个不同中文媒体真实测试；
- 3 个可复现转写质量 Issue；
- 2 个非你本人机器的安装反馈；
- 1 个 portability PR / 贡献者。
