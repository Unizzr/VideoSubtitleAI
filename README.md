# VideoSubtitleAI - 本地离线音视频转字幕工具

<div align="center">

**基于OpenAI Whisper大模型驱动的本地离线音视频转字幕工具**

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Whisper](https://img.shields.io/badge/Whisper-OpenAI-green.svg)
![FFmpeg](https://img.shields.io/badge/FFmpeg-Supported-orange.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

</div>

---

## 📋 目录

- [功能特性](#功能特性)
- [技术架构](#技术架构)
- [安装指南](#安装指南)
- [快速开始](#快速开始)
- [使用说明](#使用说明)
  - [基础功能](#基础功能)
  - [双语字幕](#双语字幕)
  - [多格式导出](#多格式导出)
  - [字幕硬嵌入](#字幕硬嵌入)
  - [字幕样式美化](#字幕样式美化)
  - [字幕编辑功能](#字幕编辑功能)
  - [语言检测优化](#语言检测优化)
- [模型选择](#模型选择)
- [项目结构](#项目结构)
- [常见问题](#常见问题)
- [更新日志](#更新日志)

---

## ✨ 功能特性

### 🎯 核心功能

| 功能 | 描述 |
|------|------|
| **多格式支持** | 支持 MP4、MOV、AVI、MKV、FLV、WMV、WEBM 等视频格式，以及 MP3、WAV、M4A、FLAC 等音频格式 |
| **高精度识别** | 基于 OpenAI Whisper 大模型，支持 99 种语言识别，时间轴精准对齐 |
| **标准字幕输出** | 生成标准 SRT / ASS / VTT 格式字幕，支持所有主流播放器 |
| **多语言支持** | 自动检测语言，支持中文、英文、日文、韩文等多国语言 |
| **自动分句断句** | 智能断句、标点符号识别，时间轴自动优化 |
| **批量处理** | 一键处理整个文件夹，支持递归扫描子目录 |
| **模型选择** | 提供 tiny/base/small/medium/large 多种模型，平衡速度与准确率 |
| **纯本地推理** | 完全离线运行，无网络请求，保护隐私安全 |

### 🚀 增强功能 (v2.0+)

| 功能 | 描述 |
|------|------|
| **双语字幕** | 支持自动生成中英双语字幕，可配置源语言、目标语言和显示顺序 |
| **字幕编辑** | 提供字幕时间轴调整、文本修改、分句合并/拆分，支持撤销/重做 |
| **多格式导出** | 支持 SRT、ASS、VTT 三种字幕格式导出 |
| **字幕硬嵌入** | 支持将字幕直接烧录到视频文件中，便于分享和播放 |
| **样式美化** | 支持自定义字幕字体、颜色、位置、描边样式，生成带样式的ASS字幕 |
| **语言检测优化** | 优化多语言混合场景的识别效果，支持自动切换语言模型 |

### 🔧 技术亮点

- **模块化设计**: 代码高度模块化，方便扩展
- **GPU 加速**: 自动检测并使用 CUDA 加速，处理速度提升 10-100 倍
- **智能优化**: 自动合并短片段、拆分超长片段，移除静音段落
- **临时文件管理**: 自动清理临时文件，节省磁盘空间
- **详细错误日志**: 完善的错误诊断和故障排除建议

---

## 🏗️ 技术架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          VideoSubtitleAI  v2.0                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                               │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                  │
│  │  命令行入口   │    │  API 接口    │    │  批量处理器    │                  │
│  │   main.py    │    │VideoSubtitleAI│    │ BatchProcessor │                  │
│  └──────┬───────┘    └──────┬───────┘    └──────┬───────┘                  │
│         │                    │                    │                            │
│         └────────────────────┼────────────────────┼────────────────────────────┘
│                              │                    │
│                              ▼                    ▼
│  ┌──────────────────────────────────────────────────────────────────────────┐
│  │                        增强功能模块 (v2.0+)                               │
│  ├──────────────┬──────────────┬──────────────┬──────────────┬─────────────┤
│  │ 双语字幕翻译 │ 字幕编辑器  │ 多格式导出  │ 字幕硬嵌入  │ 语言检测优化│
│  │Translator   │   Editor     │  Exporter   │  Embedder   │  Detector    │
│  └──────┬──────┴──────┬───────┴──────┬───────┴──────┬───────┴──────┬─────┘
│         │             │             │             │             │
│         └─────────────┴─────────────┼─────────────┴─────────────┘
│                                       │
│                                       ▼
│  ┌──────────────────────────────────────────────────────────────────────────┐
│  │                           核心处理流程                                      │
│  ├─────────────┬─────────────┬─────────────┬─────────────┬───────────────┤
│  │  音频处理   │  语音识别   │  字幕生成   │  进度日志   │  依赖检查     │
│  │AudioProcessor│SpeechRecognizer│SubtitleGen │ProgressLogger│DependencyChecker│
│  └──────┬──────┴──────┬──────┴──────┬──────┴──────┴──────┬───────┘
│         │             │             │                    │
│         ▼             ▼             ▼                    ▼
│  ┌──────────────────────────────────────────────────────────────────────────┐
│  │                      OpenAI Whisper 模型 / FFmpeg                         │
│  │         tiny / base / small / medium / large / large-v2 / large-v3       │
│  └───────────────────────────┬──────────────────────────────────────────────┘
│                              │
│                              ▼
│  ┌──────────────────────────────────────────────────────────────────────────┐
│  │                       计算层 (PyTorch)                                     │
│  │                   CPU / CUDA (NVIDIA GPU)                                 │
│  └──────────────────────────────────────────────────────────────────────────┘
└──────────────────────────────────────────────────────────────────────────────┘
```

---

## 🚀 安装指南

### 系统要求

- **操作系统**: Windows 10/11, macOS 10.15+, Linux
- **Python**: 3.8 - 3.11 (推荐 3.10)
- **内存**: 至少 8GB+ (推荐 16GB+)
- **GPU** (可选): NVIDIA GPU (支持 CUDA 11.8+)

### 步骤 1: 安装 FFmpeg (必需)

FFmpeg 用于视频音频处理，必须安装：

**Windows:**
```powershell
# 使用 winget 安装 (推荐)
winget install ffmpeg

# 或者使用 choco
choco install ffmpeg

# 或者手动下载: https://www.gyan.dev/ffmpeg/builds/
# 下载 ffmpeg-release-full_build.7z
# 解压后将 bin 目录添加到系统 PATH
```

> **重要**: 硬嵌入字幕功能需要 **FFmpeg完整版本** (包含 subtitles/ass 滤镜)。
> 建议从 https://www.gyan.dev/ffmpeg/builds/ 下载 `ffmpeg-release-full_build.7z`

**macOS:**
```bash
# 使用 Homebrew
brew install ffmpeg
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install ffmpeg
```

验证安装:
```bash
ffmpeg -version
```

### 步骤 2: 创建虚拟环境 (推荐)

```bash
# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate

# macOS/Linux:
source venv/bin/activate
```

### 步骤 3: 安装 PyTorch

根据你的系统选择合适的 PyTorch 版本：

**GPU 版本 (推荐，速度快):**
```bash
# CUDA 11.8 (Windows/Linux)
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# CUDA 12.1
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

**CPU 版本:**
```bash
pip3 install torch torchvision torchaudio
```

验证 PyTorch 安装:
```python
import torch
print(torch.__version__)
print(torch.cuda.is_available())  # GPU 版本返回 True
```

### 步骤 4: 安装项目依赖

```bash
pip install -r requirements.txt
```

或者手动安装:
```bash
pip install openai-whisper
pip install tqdm
pip install numpy
```

### 步骤 5: 检查依赖

```bash
python main.py --check-deps
```

---

## 🎬 快速开始

### 基础用法

```bash
# 使用默认模型 (base) 处理视频，生成 SRT 字幕
python main.py -i video.mp4

# 指定输出路径
python main.py -i video.mp4 -o subtitle.srt

# 使用更好的模型
python main.py -i video.mp4 -m small

# 指定语言 (自动检测也可以)
python main.py -i video.mp4 -l zh
```

### 增强功能用法

#### 1. 双语字幕

```bash
# 生成中英双语字幕 (中文在上，英文在下)
python main.py -i video.mp4 --bilingual

# 自定义双语参数
python main.py -i video.mp4 --bilingual --source-language zh --target-language en --bilingual-order zh_en

# 英文在上，中文在下
python main.py -i video.mp4 --bilingual --bilingual-order en_zh
```

#### 2. 多格式导出

```bash
# 同时导出 SRT、ASS、VTT 三种格式
python main.py -i video.mp4 --formats srt,ass,vtt

# 仅导出 ASS 格式 (带样式)
python main.py -i video.mp4 --formats ass

# 查看支持的格式
python main.py --list-formats
```

#### 3. 字幕硬嵌入

```bash
# 将字幕硬嵌入到视频中
python main.py -i video.mp4 --embed-video

# 使用高质量模式
python main.py -i video.mp4 --embed-video --embed-quality high

# 使用 GPU 加速 (需要 NVIDIA 显卡和支持 NVENC 的 FFmpeg)
python main.py -i video.mp4 --embed-video --embed-gpu

# 指定输出视频路径
python main.py -i video.mp4 --embed-video --embed-output output_with_subs.mp4
```

#### 4. 字幕样式美化

```bash
# 使用预设样式
python main.py -i video.mp4 --style yellow

# 查看所有预设样式
python main.py --list-styles

# 自定义样式
python main.py -i video.mp4 --font-name "Microsoft YaHei" --font-size 48 --font-color "#FFFF00"

# 完整自定义样式示例
python main.py -i video.mp4 \
    --style chinese_large \
    --font-name "Microsoft YaHei" \
    --font-size 56 \
    --font-color "#FFFFFF" \
    --outline-color "#000000" \
    --outline-width 3 \
    --position bottom \
    --margin-v 60
```

#### 5. 完整流程示例

```bash
# 完整流程：语音识别 + 双语字幕 + ASS样式 + 硬嵌入 + 多格式导出
python main.py -i video.mp4 \
    --bilingual \
    --formats srt,ass \
    --embed-video \
    --style chinese_large \
    --embed-quality high
```

#### 6. 仅导出模式

```bash
# 将已有的 SRT 字幕转换为 ASS 和 VTT 格式
python main.py --export-only -s existing.srt --formats ass,vtt

# 使用自定义样式转换
python main.py --export-only -s existing.srt --formats ass --style yellow
```

### 批量处理文件夹

```bash
# 处理文件夹中的所有视频
python main.py -i ./videos -o ./subtitles

# 递归处理子文件夹
python main.py -i ./videos -o ./subtitles -r

# 批量生成双语字幕并导出多格式
python main.py -i ./videos --bilingual --formats srt,ass -r
```

### 检测语言

```bash
# 仅检测视频语言，不生成字幕
python main.py -i video.mp4 --detect-language-only
```

### 查看系统信息

```bash
python main.py --check-deps --info
```

---

## 📖 使用说明

### 命令行参数详解

#### 基础参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `-i, --input` | **必需** 输入文件或文件夹路径 | - |
| `-o, --output` | 输出文件或文件夹路径（可选） | - |
| `-m, --model` | Whisper 模型大小: tiny, base, small, medium, large, large-v2, large-v3 | base |
| `-l, --language` | 语言代码: auto (自动检测), zh, en, ja, ko 等 | auto |
| `--translate` | 翻译为英文（默认是转录原语言） | False |
| `-r, --recursive` | 递归处理子文件夹 | False |
| `-v, --verbose` | 输出详细日志 | False |
| `--check-deps` | 检查依赖并退出 | - |
| `--info` | 显示系统信息 | - |
| `--detect-language-only` | 仅检测语言，不生成字幕 | - |

#### 双语字幕参数 (`--bilingual`)

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--bilingual` | 启用双语字幕生成 | False |
| `--source-language` | 源语言代码 | zh |
| `--target-language` | 目标语言代码 | en |
| `--bilingual-order` | 双语显示顺序: zh_en (中文在上), en_zh (英文在上) | zh_en |

> **说明**: 双语字幕功能需要翻译后端才能实现完整翻译。如果没有配置翻译API，程序会：
> - 中文字幕段：中文行显示原文，英文行留空
> - 英文字幕段：英文行显示原文，中文行留空
> 
> 如需完整翻译功能，请配置在线翻译API（百度、有道、DeepL等）或安装本地翻译模型。

#### 字幕导出参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--formats` | 导出格式列表，逗号分隔: srt, ass, vtt | srt |
| `--export-only` | 仅导出模式（不重新识别语音） | False |
| `-s, --subtitle` | 已有字幕文件路径（用于 --export-only 模式） | - |
| `--video-resolution` | 视频分辨率（用于 ASS 样式） | 1920x1080 |
| `--list-formats` | 列出所有支持的导出格式 | - |

#### 字幕硬嵌入参数 (`--embed-video`)

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--embed-video` | 将字幕硬嵌入到视频中 | False |
| `--embed-output` | 硬嵌入输出视频路径 | - |
| `--embed-quality` | 硬嵌入视频质量: fast, normal, high, lossless | high |
| `--embed-gpu` | 使用 GPU 加速硬嵌入 (NVENC) | False |

#### 字幕样式参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--style` | 预设样式名称: default, chinese_large, english, yellow, cyan, top | default |
| `--font-name` | 字幕字体名称 | Microsoft YaHei |
| `--font-size` | 字幕字体大小 | 48 |
| `--font-color` | 字体颜色（十六进制，如: #FFFFFF） | - |
| `--outline-color` | 描边颜色（十六进制） | - |
| `--outline-width` | 描边宽度 | 2 |
| `--position` | 字幕位置: top, middle, bottom | bottom |
| `--margin-v` | 垂直边距（像素） | 40 |
| `--list-styles` | 列出所有可用的预设样式 | - |

### 预设样式说明

| 样式名称 | 描述 | 适用场景 |
|----------|------|----------|
| `default` | 默认样式：微软雅黑，48号字，白色，底部 | 通用场景 |
| `chinese_large` | 中文大字体：微软雅黑，48号字，大描边 | 中文视频 |
| `english` | 英文字体：Arial，28号字 | 英文视频 |
| `yellow` | 黄色字幕：微软雅黑，48号字，黄色 | 高对比度 |
| `cyan` | 青色字幕：微软雅黑，48号字，青色 | 高对比度 |
| `top` | 顶部显示：微软雅黑，40号字，顶部 | 顶部显示 |

### 模型选择指南

| 模型 | 大小 | 参数 | 速度 | 准确率 | VRAM 需求 | 适用场景 |
|------|------|------|------|--------|-----------|----------|
| `tiny` | 39 MB | 39M | 最快 | 较低 | ~1 GB | 快速预览、粗略处理 |
| `base` | 74 MB | 74M | 快 | 中 | ~1 GB | 日常使用、视频剪辑 |
| `small` | 244 MB | 244M | 中等 | 较高 | ~2 GB | 大多数场景推荐 |
| `medium` | 769 MB | 769M | 较慢 | 高 | ~5 GB | 专业内容、高质量要求 |
| `large` | 1.5 GB | 1550M | 最慢 | 最高 | ~10 GB | 最高精度要求 |
| `large-v2` | 1.5 GB | 1550M | 最慢 | 最高 | ~10 GB | 改进版 large |
| `large-v3` | 1.5 GB | 1550M | 最慢 | 最高 | ~10 GB | 最新版本，推荐 |

**建议:**
- **大多数场景推荐使用 `small` 或 `medium`**
- **中文语音清晰视频** 建议 `small` 或 `medium`
- **低配置电脑** 用 `base` 或 `tiny`
- **高要求场景** 用 `large` 或 `large-v3`

### 语言代码参考

| 语言 | 代码 | 语言 | 代码 |
|------|------|------|------|
| 自动检测 | auto | 英文 | en |
| 中文 | zh | 日文 | ja |
| 韩文 | ko | 法文 | fr |
| 德文 | de | 西班牙文 | es |
| 俄文 | ru | 葡萄牙文 | pt |
| 意大利文 | it | 荷兰文 | nl |

Whisper 支持 99 种语言，完整列表请参考 [Whisper 官方文档](https://github.com/openai/whisper)

---

## 📁 项目结构

```
VideoSubtitleAI/
├── __init__.py                  # 包初始化文件
├── main.py                      # 主程序入口，命令行接口
├── audio_processor.py          # 音频处理模块
├── speech_recognizer.py        # 语音识别模块 (Whisper)
├── subtitle_generator.py        # 基础字幕生成模块 (SRT)
├── batch_processor.py          # 批量处理模块
├── progress_logger.py           # 进度显示和日志模块
├── dependency_checker.py        # 依赖检查模块
│
├── subtitle_models.py           # ✨ 统一数据模型 (v2.0+)
├── subtitle_translator.py       # ✨ 双语字幕翻译模块 (v2.0+)
├── subtitle_editor.py           # ✨ 字幕编辑模块 (v2.0+)
├── subtitle_exporter.py         # ✨ 多格式导出模块 (v2.0+)
├── subtitle_embedder.py         # ✨ 字幕硬嵌入模块 (v2.0+)
├── language_detector.py         # ✨ 语言检测优化模块 (v2.0+)
├── video_subtitle_enhanced.py   # ✨ 增强版主模块 (v2.0+)
│
├── test_fixes.py                # 修复验证测试脚本
├── test_modules.py              # 模块测试脚本
├── requirements.txt             # Python 依赖包
└── README.md                    # 项目说明文档
```

### 核心模块说明 (v2.0+)

#### 1. subtitle_models.py - 统一数据模型

定义了所有字幕相关的数据结构：

- **SubtitleSegment**: 字幕段数据类
  - `id`: 段落ID
  - `start/end`: 开始/结束时间
  - `text`: 原始文本
  - `text_zh/text_en`: 中/英文字幕文本
  - `is_bilingual`: 是否为双语字幕
  - `style_name`: 样式名称

- **SubtitleStyle**: 字幕样式数据类
  - 支持 ASS 格式的完整样式定义
  - 字体、颜色、描边、位置等

- **SubtitleDocument**: 字幕文档
  - 统一管理多个字幕段
  - 样式集合

#### 2. subtitle_translator.py - 双语字幕翻译

支持多种翻译后端：

- **WhisperTranslator**: 使用 Whisper 内置翻译功能
- **OnlineAPITranslator**: 在线翻译 API（百度、谷歌、DeepL、有道）
- **LocalModelTranslator**: 本地翻译模型（Helsinki-NLP OPUS-MT）
- **DummyTranslator**: 模拟翻译器（用于测试和无翻译后端场景）

#### 3. subtitle_editor.py - 字幕编辑功能

提供完整的字幕编辑能力：

- **文本编辑**: 修改字幕文本
- **时间轴调整**: 调整开始/结束时间
- **分段操作**: 合并/拆分字幕段
- **查找替换**: 批量替换文本
- **撤销/重做**: 完整的历史记录栈

#### 4. subtitle_exporter.py - 多格式导出

支持三种字幕格式：

- **SRT**: SubRip 格式 - 最通用，纯文本无样式
- **ASS**: Advanced SubStation Alpha - 支持丰富的样式定义
- **VTT**: WebVTT - Web 视频文本轨道，HTML5 原生支持

#### 5. subtitle_embedder.py - 字幕硬嵌入

使用 FFmpeg 将字幕烧录到视频：

- 支持 SRT 和 ASS 字幕
- 支持 GPU 加速 (NVENC)
- 多种质量预设
- 详细的错误诊断和故障排除建议

#### 6. language_detector.py - 语言检测优化

- 基于字符特征的快速语言检测
- 支持中/英/日/韩/俄/法/德/西/葡/意等语言
- 多语言混合场景分析
- 置信度评估

---

## ❓ 常见问题

### Q1: 第一次运行很慢？

**A**: 第一次运行时会自动下载 Whisper 模型，模型大小从 39MB 到 1.5GB 不等。下载完成后，后续运行会快很多。

你也可以手动下载模型放到 `~/.cache/whisper/` 目录：
- https://openaipublic.azureedge.net/main/whisper/models/

### Q2: GPU 加速不工作？

**A**: 请检查：
1. 安装了 CUDA 版本的 PyTorch
2. NVIDIA 驱动程序是最新的
3. CUDA 版本与 PyTorch 匹配

验证：
```python
import torch
print(torch.cuda.is_available())  # 应该返回 True
print(torch.cuda.get_device_name(0))  # 显示 GPU 名称
```

### Q3: 内存不足？

**A**: 解决方案：
1. 使用更小的模型（tiny 或 base）
2. 关闭其他占用内存的程序
3. 使用交换空间（虚拟内存）
4. 考虑升级硬件

### Q4: 字幕不准确？

**A**: 提高准确率的方法：
1. 使用更大的模型（medium 或 large）
2. 确保音频质量良好
3. 尝试指定语言而不是自动检测
4. 检查视频中是否有清晰的语音

### Q5: 字幕硬嵌入失败？

**A**: 常见原因和解决方案：

1. **FFmpeg 版本问题**
   - 确保安装了 **完整版本** 的 FFmpeg
   - Windows 用户请从 https://www.gyan.dev/ffmpeg/builds/ 下载 `ffmpeg-release-full_build.7z`

2. **路径包含特殊字符**
   - 尝试将视频和字幕文件移动到简单路径（如 `C:\Videos\`）
   - 避免路径中包含空格、中文或特殊字符

3. **字幕格式问题**
   - 建议使用 ASS 格式字幕，样式支持更完整
   - 检查字幕文件编码是否为 UTF-8

### Q6: 双语字幕只有一种语言？

**A**: 这是正常行为，说明没有配置翻译后端。

**当前行为**：
- 中文字幕段：中文行显示原文，英文行留空
- 英文字幕段：英文行显示原文，中文行留空

**如需完整翻译功能**：

方式一：配置在线翻译 API
```python
# 在代码中配置（未来版本将支持配置文件）
from subtitle_translator import OnlineAPITranslator

translator = OnlineAPITranslator(
    api_type="baidu",
    app_id="your_app_id",
    api_key="your_api_key"
)
```

方式二：安装本地翻译模型
```bash
pip install transformers torch sentencepiece
# 程序会自动尝试加载本地模型
```

### Q7: ASS 样式不生效？

**A**: 请检查：

1. **播放器是否支持 ASS 样式**
   - 推荐使用 **MPC-HC**、**PotPlayer**、**VLC** 等支持完整 ASS 样式的播放器
   - 某些内置播放器（如浏览器、部分手机播放器）可能不支持样式

2. **确认导出格式为 ASS**
   ```bash
   python main.py -i video.mp4 --formats ass
   ```

3. **使用预设样式**
   ```bash
   python main.py -i video.mp4 --formats ass --style yellow
   ```

### Q8: 生成的字幕在播放器无法播放？

**A**: 检查：
1. 字幕文件名与视频文件名相同（除扩展名不同）
2. 字幕文件编码是 UTF-8
3. 播放器支持对应格式（SRT/ASS/VTT）

---

## 📝 更新日志

### v2.0.0 (2024-xx-xx)

**✨ 新增功能**
- **双语字幕生成**: 支持自动生成中英双语字幕
- **字幕编辑功能**: 提供字幕时间轴调整、文本修改、分句合并/拆分
- **多格式导出**: 支持 SRT、ASS、VTT 三种字幕格式导出
- **字幕硬嵌入**: 支持将字幕直接烧录到视频文件中
- **样式美化**: 支持自定义字幕字体、颜色、位置、描边样式
- **语言检测优化**: 优化多语言混合场景的识别效果

**🔧 改进**
- 完善的错误诊断和故障排除建议
- 更详细的日志输出
- 更好的 Windows 路径处理
- FFmpeg 版本检查和验证

### v1.0.0 (2024-xx-xx)

- 初始版本发布
- 支持多种音视频格式
- 基于 Whisper 模型的语音识别
- 生成标准 SRT 字幕
- 支持批量处理
- 支持多种模型大小选择
- 实时进度显示和日志记录

---

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📞 联系方式

如有问题或建议，请通过以下方式联系：

- 提交 Issue
- 发送邮件

---

## 🙏 致谢

- [OpenAI Whisper](https://github.com/openai/whisper) - 强大的语音识别模型
- [FFmpeg](https://ffmpeg.org/) - 音视频处理工具
- [PyTorch](https://pytorch.org/) - 深度学习框架
- [Helsinki-NLP](https://github.com/Helsinki-NLP) - 开源翻译模型

---

<div align="center">

**如果这个项目对你有帮助，请给个 ⭐ Star！**

</div>
