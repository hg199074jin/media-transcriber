# 手机音视频采集与本地知识转写方案

- 版本：V1.0（设计记录）
- 日期：2026-11-27
- 状态：音频/视频硬件链路待实机验证；下游转写能力参见项目 README。
- 范围：仅处理自有内容或权利人允许录制、导出及转写的内容。播放授权不当然等于复制、录制或传播授权。不破解播放器、提取密钥、移除 DRM/HDCP 或绕过录制限制。不将课程原文件、授权码、个人信息或转写全文提交公开仓库。

## 1. 目的与背景

某些课程只能在已授权的手机播放器上观看，无法直接取得可用于本地 ASR 的普通媒体文件。希望在明确录制/转写权限的前提下，将正常可输出的音频（可选视频）传至 Mac 工作台，转换为结构化 Markdown，供后续文档切片、Agent 总结及个人知识管理。尽量利用已有设备和项目，不重复开发转写引擎。

本方案区分正常媒体采集与受保护媒体的授权访问。若播放器禁止录制、导出或外部输出，使用平台官方客户端、授权导出、讲义或向权利人申请许可，不尝试规避限制。

## 2. 总体架构

```mermaid
flowchart TD
    A[有权录制的手机媒体] --> B[正常音频输出]
    A --> C[允许的视频输出或官方导出]
    B --> D[USB 音频接口 + Audacity]
    C --> E[UVC 视频采集卡 + OBS 或授权文件]
    D --> F[已完成的 WAV 文件]
    E --> G[已完成的 MP4 或 MKV 文件]
    F --> H[media-transcriber]
    G --> H
    H --> I[Markdown + metadata.yaml]
    I --> J[docchunk]
    J --> K[Agent 总结与知识蒸馏]
```

采集与转写分离：不修改现有 ASR 引擎，不在 V1 中开发实时录音、播放器控制或视频解密模块。

## 3. 音频采集方案（原讨论方案）

### 3.1 设备清单

| 设备 | 示例或要求 | 用途 |
| --- | --- | --- |
| 手机 | 已授权且允许音频输出、录制的设备 | 正常播放 |
| Type-C 转 3.5 mm 音频转接线 | 绿联，带 DAC 的有源款，须兼容手机 | 数字音频转模拟音频 |
| 3.5 mm TRS 转双 RCA 线 | 雷克森或同规格；两端公头 | 连接立体声线级输入 |
| 外置 USB 音频接口 | Behringer UCA222（UCA202 可作为备选，需验证） | 模拟音频数字化 |
| USB-A 转 USB-C 转接器 | 仅在电脑缺少对应接口时需要 | 声卡连接 Mac |
| 录音软件 | Audacity | 保存 WAV |

### 3.2 正常音频连接（适用于允许录制的内容）

手机 → USB-C DAC → 3.5 mm 转双 RCA → UCA222 的 RCA INPUT L/R（不是 OUTPUT） → USB → Mac → Audacity。

Audacity 使用 Core Audio（Windows 可使用 MME）；输入设备选择系统实际识别的 USB Audio CODEC 或对应接口名，立体声、48 kHz、16-bit PCM WAV 为建议归档格式。先低音量试录，确认双声道、无明显失真或底噪，避免削波；记录完成后再导出。手机原生耳机口如可用且符合输出要求，可省略 DAC。长时录制应检查供电、散热与存储。UCA222 只有音频接口，不能接收视频。

### 3.3 验收

先使用自有测试音频录制 1–2 分钟，试听、检查文件时长及完整性；再对明确允许录制的课程进行试录。每次记录设备、来源授权、采集日期及异常。不以黑屏或受保护信号作为需要绕过的故障。

## 4. 视频传输及采集（可选扩展）

视频传输与视频录制是两个不同能力：手机可能允许外部显示而禁止保存。应优先检查平台官方电脑客户端、官方投屏或授权导出选项，确认手机具体型号与 USB-C DisplayPort Alt Mode/其他有线视频输出能力（Type-C 接口本身不代表支持视频）。

| 路线 | 条件 | 结论 |
| --- | --- | --- |
| 官方客户端/授权导出 | 平台提供并允许使用 | 优先；无需采集卡 |
| 官方无线投屏 | 手机、接收端及播放器支持 | 可实时观看，不当然具有录制权 |
| USB-C 转 HDMI + UVC 采集卡 | 手机支持视频输出，信号允许采集 | 可将普通 HDMI 音视频接入 OBS |
| 受 HDCP 或安全显示保护的信号 | 播放器或系统限制 | 普通采集卡可能黑屏/无信号；停止采集，申请官方权限 |

正常视频链路：支持视频输出的手机 → 兼容 USB-C/HDMI 转接器 → HDMI 线 → 支持 macOS 的 UVC HDMI 采集卡（HDMI IN） → USB → Mac → OBS Studio。Mac mini 的 HDMI 口是输出而不是输入。

可选规格：1080p30 足以作为一般课件视频的起点，1080p60 按需要；检查采集卡同时支持 HDMI 音频输入、USB 连接带宽及 Apple Silicon 兼容性。若允许的 HDMI 音频正常，通常无需另接 UCA222。若采用独立音频接口，需要验证音画同步。OBS 对普通内容可先录 MKV，按需封装为 MP4。先验证自有视频及授权输出，再决定是否购买设备；未知手机型号及具体播放器限制，因此不承诺加密课程的采集可行性。

注意：当前项目对视频文件的处理仅提取音轨进行 ASR，不会自动理解 PPT、画面文字、代码演示或图表。如确有获准保存的画面，后续可独立设计画面 OCR/关键帧与时间锚点对齐功能；本次没有实现该功能。

## 5. 接入现有 media-transcriber

以本仓库 README 当前配置为准，主模型为 FunAudioLLM/Fun-ASR-Nano-2512 + FSMN-VAD（不是早期讨论的 SenseVoiceSmall），Apple Silicon 上优先 MPS。媒体格式包括 WAV、MP4、MKV 等。

### 手动转写

```bash
uv run media-transcriber doctor
uv run media-transcriber transcribe "/绝对路径/已授权课程.wav" --device auto --timestamp 10m
```

如需更细时间锚点，使用 `--timestamp 5m`；中文财会审计课程可使用 `--glossary audit`。不引入逐句时间戳或说话人识别作为本方案强制功能。

### Inbox 自动处理

```bash
uv run media-transcriber watch
```

待录音/录像彻底停止并导出后，再将文件移动到配置的 Inbox（默认 /Volumes/ORICO/MediaTranscriber/inbox/）。不要把正在写入的录制文件直接放进 Inbox，以免稳定性检测误判。下游按现有 processing、processed、failed、output 与 SQLite 状态流程运行，生成 Markdown 和 metadata.yaml，随后交给 docchunk 及 Agent。课程原始资料和衍生文本留在有权限的本地目录。

## 6. 实施顺序与验收标准

1. 权限检查：确认内容所有者允许录制、保存、转写及预期用途；不满足则使用官方方式。
2. 音频试验：优先复用已有设备，完成短样本录音及一次端到端转写，检查音质、时长、专业术语、时间锚点和输出文件。
3. 视频可行性检查：确认手机型号、官方输出能力、播放器限制和录制授权；用自有非受保护视频验证正常显示及音频输出。未确认前不采购采集卡。
4. 视频扩展：仅对允许采集的信号，验证短样本画面清晰度、音画同步、保存完整性和 ASR 接入。若保护导致无法输出或采集，停止该路线。
5. 长时验证：在获准内容上验证至少一个完整课时；检查断电、存储不足、采集中断及转写失败重试。先完成采集文件，再投递 Inbox。

## 7. 官方参考

- Behringer UCA222 产品页：https://behringer.com/en/products/0805-AAG
- Audacity：https://www.audacityteam.org/
- OBS Studio：https://obsproject.com/
- OBS 关于 UVC 采集设备：https://obsproject.com/kb/faq-game-capture
- Elgato 关于 HDCP 采集限制：https://help.elgato.com/hc/en-us/articles/360040482032-HDCP-and-Elgato-Capture-devices
- Android 安全显示兼容要求：https://source.android.com/docs/compatibility/15/android-15-cdd
- 下游转写：[项目 README](../../README.md)；文档切片：[docchunk](https://github.com/hg199074jin/docchunk)。

## 8. 尚待确认

手机型号、播放器的官方外部输出能力、课程录制及转写许可、已有设备是否齐全、具体硬件兼容性。本文为方案设计，不代表已完成任何手机、声卡、采集卡实测，也不保证特定加密课程可输出。
