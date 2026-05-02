# VideoSubtitleAI Web 版

基于 OpenAI Whisper 的全栈 Web 版音视频转字幕工具。

---

## 📋 目录

- [功能特性](#功能特性)
- [技术栈](#技术栈)
- [项目结构](#项目结构)
- [安装指南](#安装指南)
- [快速启动](#快速启动)
- [API 文档](#api-文档)
- [常见问题](#常见问题)

---

## ✨ 功能特性

### 🎯 核心功能

| 功能 | 描述 |
|------|------|
| **网页上传** | 拖拽上传 MP4/MP3 等音视频文件，一键生成字幕 |
| **实时进度** | WebSocket 实时推送处理进度和日志，带进度条显示 |
| **自动语言检测** | 支持 99 种语言自动检测，可手动指定 |
| **双语字幕** | 支持中英双语字幕生成 |
| **在线编辑** | 改文字、调时间轴、合并/拆分句子，支持撤销/重做 |
| **多格式导出** | 支持 SRT/ASS/VTT 三种格式导出 |
| **字幕嵌入** | 可将字幕直接硬嵌入视频文件 |
| **自定义样式** | 字体、颜色、位置、描边样式自定义 |
| **批量处理** | 支持多文件批量上传处理，实时进度跟踪 |

### 🚀 界面特性

- **简洁现代**: 响应式设计，电脑端完美适配
- **实时反馈**: WebSocket 实时推送进度和日志
- **用户友好**: 拖拽上传、一键处理、可视化操作

---

## 🛠️ 技术栈

### 后端

| 技术 | 版本 | 用途 |
|------|------|------|
| **Python** | 3.8+ | 核心开发语言 |
| **FastAPI** | 0.104+ | 现代异步 Web 框架 |
| **Uvicorn** | 0.24+ | ASGI 服务器 |
| **Jinja2** | 3.1+ | 模板引擎 |
| **OpenAI Whisper** | 20231117+ | 核心语音识别模型 |
| **PyTorch** | 2.0+ | 深度学习框架 (Whisper 依赖) |
| **FFmpeg** | 6.0+ | 音视频处理工具 |

### 前端

| 技术 | 版本 | 用途 |
|------|------|------|
| **HTML5** | - | 页面结构 |
| **CSS3 (Tailwind CSS)** | 3.3+ | 样式框架 (CDN) |
| **Vanilla JavaScript** | - | 交互逻辑 |
| **WebSocket** | - | 实时通信 |
| **RemixIcon** | 3.5+ | 图标库 (CDN) |

---

## 📁 项目结构

```
VideoSubtitleAI/
├── web/                              # Web版核心目录
│   ├── __init__.py                   # 包初始化
│   ├── config.py                     # 配置管理
│   ├── server.py                     # FastAPI 主服务器
│   ├── tasks.py                      # 任务管理模块
│   ├── processor.py                  # 核心处理器
│   ├── websocket_manager.py          # WebSocket 连接管理
│   │
│   ├── templates/                    # HTML 模板
│   │   ├── index.html                # 主页 (单文件处理)
│   │   ├── editor.html               # 字幕编辑器
│   │   └── batch.html                # 批量处理页面
│   │
│   ├── static/                       # 静态资源
│   │   ├── css/
│   │   │   ├── style.css             # 全局样式
│   │   │   └── editor.css            # 编辑器样式
│   │   │
│   │   └── js/
│   │       ├── app.js                # 主页逻辑
│   │       ├── editor.js             # 编辑器逻辑
│   │       └── batch.js              # 批量处理逻辑
│   │
│   ├── uploads/                      # 上传文件目录 (自动创建)
│   ├── outputs/                      # 输出文件目录 (自动创建)
│   ├── temp/                         # 临时文件目录 (自动创建)
│   └── logs/                         # 日志目录 (自动创建)
│
├── run_web.py                        # Web版启动脚本
├── main.py                           # 命令行版本入口
├── requirements.txt                  # Python 依赖包
└── README.md                         # 主文档
```

---

## 🚀 安装指南

### 系统要求

| 组件 | 要求 |
|------|------|
| **操作系统** | Windows 10/11, macOS 10.15+, Linux |
| **Python** | 3.8 - 3.11 (推荐 3.10) |
| **内存** | 至少 8GB+ (推荐 16GB+) |
| **GPU** (可选) | NVIDIA GPU (支持 CUDA 11.8+) |
| **磁盘空间** | 至少 5GB 可用空间 |

### 步骤 1: 安装 FFmpeg (必需)

FFmpeg 用于视频音频处理，必须安装：

**Windows:**
```powershell
# 使用 winget 安装 (推荐)
winget install Gyan.FFmpeg

# 或者使用 choco
choco install ffmpeg

# 或者手动下载: https://www.gyan.dev/ffmpeg/builds/
# 下载 ffmpeg-release-full_build.7z
# 解压后将 bin 目录添加到系统 PATH
```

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

**GPU 版本 (推荐，速度提升 10-100 倍):**
```bash
# CUDA 11.8 (Windows/Linux)
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# CUDA 12.1
pip3 install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

**CPU 版本 (速度较慢):**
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

这会安装所有必需的依赖：
- `openai-whisper` - 核心语音识别模型
- `fastapi` - Web 框架
- `uvicorn` - ASGI 服务器
- `jinja2` - 模板引擎
- `python-multipart` - 文件上传支持
- `numpy`, `tqdm`, `colorama` 等辅助库

### 步骤 5: 验证安装

运行命令行版本检查依赖：
```bash
python main.py --check-deps
```

---

## 🎬 快速启动

### 方式 1: 使用启动脚本 (推荐)

```bash
# 激活虚拟环境后
python run_web.py
```

### 方式 2: 使用 Uvicorn 命令

```bash
# 开发模式 (带热重载)
uvicorn web.server:app --reload --host 0.0.0.0 --port 8000

# 生产模式
uvicorn web.server:app --host 0.0.0.0 --port 8000 --workers 2
```

### 访问界面

启动后，在浏览器中访问：

| 地址 | 功能 |
|------|------|
| `http://localhost:8000` | 主页 - 单文件处理 |
| `http://localhost:8000/batch` | 批量处理页面 |
| `http://localhost:8000/editor?task_id=xxx` | 字幕编辑器 |
| `http://localhost:8000/docs` | FastAPI 自动文档 (Swagger UI) |
| `http://localhost:8000/redoc` | FastAPI ReDoc 文档 |

---

## 📖 使用说明

### 1. 单文件处理

1. 打开 `http://localhost:8000`
2. 点击或拖拽上传音视频文件
3. 选择处理选项：
   - **模型选择**: tiny/base/small/medium/large (更大模型更准确但更慢)
   - **语言**: 自动检测或手动指定
   - **导出格式**: SRT/ASS/VTT
   - **双语字幕**: 勾选生成中英双语
   - **样式设置**: 自定义字体、颜色、位置等
4. 点击「开始处理」
5. 实时查看进度和日志
6. 处理完成后下载文件或进入编辑器

### 2. 字幕编辑

处理完成后，点击「编辑字幕」按钮进入编辑器：

| 功能 | 操作 |
|------|------|
| **修改文字** | 双击字幕文本，编辑后点击其他区域完成 |
| **调整时间** | 直接修改开始/结束时间输入框 |
| **合并字幕** | 多选连续字幕，点击「合并」按钮 |
| **拆分字幕** | 点击「拆分」图标，输入拆分时间点 |
| **删除字幕** | 点击「删除」图标 |
| **时间移位** | 选中字幕后，点击「提前」或「延后」按钮 |
| **撤销/重做** | 使用顶部的撤销/重做按钮 |
| **保存** | 点击「保存」按钮保存修改 |
| **导出** | 点击「导出」选择格式下载 |

### 3. 批量处理

1. 打开 `http://localhost:8000/batch`
2. 拖拽多个文件到上传区域
3. 配置统一的处理选项
4. 点击「开始批量处理」
5. 实时查看总体进度和当前处理文件
6. 处理完成后查看结果列表

---

## 📡 API 文档

### REST API

| 方法 | 路径 | 描述 |
|------|------|------|
| `GET` | `/api/config` | 获取配置信息 (模型、语言、格式等) |
| `POST` | `/api/upload` | 上传单个文件 |
| `POST` | `/api/upload/batch` | 上传多个文件 (批量) |
| `POST` | `/api/process/{task_id}` | 启动处理任务 |
| `GET` | `/api/tasks` | 获取所有任务列表 |
| `GET` | `/api/tasks/{task_id}` | 获取单个任务详情 |
| `POST` | `/api/tasks/{task_id}/cancel` | 取消任务 |
| `DELETE` | `/api/tasks/{task_id}` | 删除任务 |
| `GET` | `/api/download/{task_id}/{format}` | 下载输出文件 |
| `POST` | `/api/editor/{task_id}/save` | 保存编辑后的字幕 |

### WebSocket 连接

| 路径 | 描述 |
|------|------|
| `ws://localhost:8000/ws/{task_id}` | 任务专属连接 (接收任务进度) |
| `ws://localhost:8000/ws` | 广播连接 (接收所有任务列表) |

### WebSocket 消息格式

```json
{
  "type": "task_progress",
  "task_id": "uuid-string",
  "data": {
    "status": "processing",
    "progress": {
      "stage": "recognizing_speech",
      "stage_name": "语音识别",
      "progress": 45.5,
      "message": "正在识别第 10 段...",
      "logs": ["..."],
      "total_files": 1,
      "processed_files": 0
    }
  },
  "timestamp": "2024-01-01T00:00:00.000Z"
}
```

**消息类型:**
- `task_progress` - 任务进度更新
- `task_status` - 任务状态变更 (完成/失败/取消)
- `task_log` - 单条日志消息
- `task_list` - 任务列表广播

---

## 🎨 界面预览

### 主页功能

- **上传区域**: 拖拽上传，支持点击选择
- **处理选项**:
  - 模型选择 (tiny/large 等)
  - 语言选择
  - 导出格式 (SRT/ASS/VTT)
  - 双语字幕开关
  - 样式设置 (展开面板)
- **进度显示**: 实时进度条、阶段名称、耗时统计
- **日志面板**: 滚动查看处理日志
- **结果区域**: 下载按钮、编辑入口
- **任务历史**: 最近任务列表

### 编辑器功能

- **左侧面板**:
  - 样式设置 (字体大小、颜色、描边)
  - 快捷操作 (合并/拆分/移位)
  - 统计信息 (段数、字数、时长)
- **右侧区域**:
  - 视频预览区
  - 时间轴控制
  - 字幕列表表格
- **工具栏**:
  - 撤销/重做
  - 保存
  - 导出

### 批量处理功能

- **多文件上传**: 同时选择多个文件
- **统一配置**: 所有文件使用相同处理参数
- **总体进度**: 显示已处理/总数
- **当前文件**: 显示正在处理的文件名
- **详细日志**: 实时滚动日志
- **结果面板**: 成功/失败统计，详细列表

---

## ⚙️ 配置说明

主要配置在 `web/config.py` 中：

```python
@dataclass
class Settings:
    # 文件大小限制 (500MB)
    MAX_FILE_SIZE: int = 500 * 1024 * 1024
    
    # 最大并发任务数
    MAX_CONCURRENT_TASKS: int = 2
    
    # 默认模型
    DEFAULT_MODEL: str = "base"
    
    # 可用模型
    AVAILABLE_MODELS: List[str] = [
        "tiny", "base", "small", "medium", "large", "large-v2", "large-v3"
    ]
    
    # 支持的格式
    SUPPORTED_AUDIO_FORMATS = [".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg", ".wma"]
    SUPPORTED_VIDEO_FORMATS = [".mp4", ".mov", ".avi", ".mkv", ".flv", ".wmv", ".webm", ".m4v"]
```

### 模型选择指南

| 模型 | 大小 | 速度 | 准确率 | VRAM 需求 | 适用场景 |
|------|------|------|--------|-----------|----------|
| `tiny` | 39 MB | 最快 | 较低 | ~1 GB | 快速预览 |
| `base` | 74 MB | 快 | 中 | ~1 GB | 日常使用 |
| `small` | 244 MB | 中等 | 较高 | ~2 GB | 大多数场景 |
| `medium` | 769 MB | 较慢 | 高 | ~5 GB | 专业内容 |
| `large` | 1.5 GB | 最慢 | 最高 | ~10 GB | 最高精度 |

> **提示**: 第一次运行时会自动下载模型，后续运行会快很多。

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
1. 使用更小的模型 (tiny 或 base)
2. 关闭其他占用内存的程序
3. 考虑升级硬件

### Q4: 字幕不准确？

**A**: 提高准确率的方法：
1. 使用更大的模型 (medium 或 large)
2. 确保音频质量良好
3. 尝试指定语言而不是自动检测

### Q5: 字幕硬嵌入失败？

**A**: 常见原因：

1. **FFmpeg 版本问题**
   - 确保安装了 **完整版本** 的 FFmpeg
   - Windows 用户请从 https://www.gyan.dev/ffmpeg/builds/ 下载 `ffmpeg-release-full.7z`

2. **字幕格式问题**
   - 建议使用 ASS 格式字幕，样式支持更完整

### Q6: WebSocket 连接断开？

**A**: WebSocket 会在以下情况断开：
- 网络问题 (自动重连逻辑可增强)
- 页面刷新
- 服务器重启

当前实现会在页面加载时重新获取任务状态。

### Q7: 如何修改监听端口？

**A**: 编辑 `run_web.py` 或使用命令行参数：

```bash
# 修改启动脚本
uvicorn web.server:app --host 0.0.0.0 --port 8080
```

### Q8: 可以在局域网内访问吗？

**A**: 可以。启动时使用 `--host 0.0.0.0`：

```bash
python run_web.py
# 或者
uvicorn web.server:app --host 0.0.0.0 --port 8000
```

然后其他设备通过 `http://<你的IP>:8000` 访问。

> **注意**: 确保防火墙允许 8000 端口访问。

---

## 🔧 故障排除

### 依赖检查

运行以下命令检查依赖状态：
```bash
python main.py --check-deps
```

### 常见错误

#### ImportError: No module named 'fastapi'
```bash
pip install fastapi uvicorn jinja2 python-multipart
```

#### FFmpegNotFoundError
确保 FFmpeg 已安装并添加到系统 PATH。

#### CUDA out of memory
使用更小的模型，或关闭其他占用显存的程序。

#### RuntimeError: CUDA error: device-side assert triggered
这通常表示 GPU 显存不足，尝试使用 CPU 模式或更小的模型。

---

## 📝 更新日志

### v2.0.0 (2024)

**✨ 新增 Web 版功能**
- **全栈 Web 应用**: 基于 FastAPI + Jinja2 + 原生 JS
- **实时进度**: WebSocket 实时推送处理进度和日志
- **在线编辑器**: 文本编辑、时间轴调整、合并/拆分、撤销/重做
- **批量处理**: 多文件上传、统一配置、总体进度跟踪
- **现代界面**: 响应式设计、拖拽上传、进度动画

**🔧 技术亮点**
- **模块化设计**: 配置、任务、处理、WebSocket 完全分离
- **异步处理**: FastAPI 异步 + 线程池执行同步任务
- **状态管理**: 完善的任务状态机 (pending/queued/processing/completed/failed/cancelled)
- **内存友好**: 并发控制、任务清理、历史记录管理

---

## 📄 许可证

MIT License

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

## 🙏 致谢

- [OpenAI Whisper](https://github.com/openai/whisper) - 强大的语音识别模型
- [FFmpeg](https://ffmpeg.org/) - 音视频处理工具
- [FastAPI](https://fastapi.tiangolo.com/) - 现代 Web 框架
- [Tailwind CSS](https://tailwindcss.com/) - 实用优先的 CSS 框架
- [RemixIcon](https://remixicon.com/) - 开源图标库

---

<div align="center">

**如果这个项目对你有帮助，请给个 ⭐ Star！**

</div>
