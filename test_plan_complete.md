# VideoSubtitleAI Web 版完整测试计划

> 测试日期: 2026-05-02  
> 测试环境: Windows 10/11, Python 3.10, FastAPI 0.104+  
> 项目版本: v2.0.0

---

## 目录

1. [测试环境准备](#1-测试环境准备)
2. [测试文件上传](#2-测试文件上传)
3. [测试字幕生成](#3-测试字幕生成)
4. [测试字幕编辑](#4-测试字幕编辑)
5. [测试导出下载](#5-测试导出下载)
6. [测试字幕硬嵌入](#6-测试字幕硬嵌入)
7. [测试批量处理与 WebSocket](#7-测试批量处理与-websocket)
8. [测试接口稳定性](#8-测试接口稳定性)
9. [测试结果记录模板](#9-测试结果记录模板)

---

## 1. 测试环境准备

### 1.1 前置条件

```bash
# 1. 确认 Python 版本
python --version  # 需要 3.8 - 3.11

# 2. 激活虚拟环境
venv\Scripts\activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 安装 FFmpeg (必需)
winget install Gyan.FFmpeg  # Windows
# 或手动下载: https://www.gyan.dev/ffmpeg/builds/

# 5. 验证 FFmpeg
ffmpeg -version

# 6. 验证依赖
python main.py --check-deps
```

### 1.2 测试文件准备

| 文件名 | 类型 | 大小 | 用途 | 准备方法 |
|--------|------|------|------|----------|
| `test_valid.mp4` | 有效视频 | ~50MB | 正常上传测试 | 使用 FFmpeg 创建短测试视频 |
| `test_valid.mp3` | 有效音频 | ~10MB | 正常上传测试 | 转换视频或下载测试音频 |
| `test_valid.wav` | 有效音频 | ~20MB | 格式兼容性测试 | 同上 |
| `test_valid.mov` | 有效视频 | ~30MB | 格式兼容性测试 | 使用 QuickTime 格式 |
| `test_empty.mp4` | 空文件 | 0 KB | 异常测试 | 创建空文件 |
| `test_invalid.txt` | 无效格式 | ~1KB | 格式拒绝测试 | 文本文件 |
| `test_large.mp4` | 超大文件 | >500MB | 大小限制测试 | 使用 FFmpeg 生成 |
| `test_corrupted.mp4` | 损坏文件 | ~1MB | 错误处理测试 | 修改文件头 |

**快速创建测试文件命令:**
```powershell
# 创建空文件
New-Item -ItemType File -Path "test_files\test_empty.mp4" -Force

# 创建无效文本文件
echo "This is not a valid video file" > test_files\test_invalid.txt

# 创建损坏视频文件 (修改有效视频的文件头)
# 手动: 用十六进制编辑器修改有效视频的前几个字节
```

### 1.3 启动测试服务器

```bash
# 开发模式 (带热重载)
uvicorn web.server:app --reload --host 127.0.0.1 --port 8000

# 或使用启动脚本
python run_web.py

# 访问测试页面
# 主页: http://localhost:8000
# API文档: http://localhost:8000/docs
# 批量处理: http://localhost:8000/batch
```

---

## 2. 测试文件上传

### 2.1 测试用例总览

| 测试ID | 测试项 | 优先级 | 测试类型 |
|--------|--------|--------|----------|
| TC-UPLOAD-001 | 有效 MP4 视频上传 | 高 | 功能测试 |
| TC-UPLOAD-002 | 有效 MP3 音频上传 | 高 | 功能测试 |
| TC-UPLOAD-003 | 有效 WAV 音频上传 | 中 | 功能测试 |
| TC-UPLOAD-004 | 有效 MOV 视频上传 | 中 | 功能测试 |
| TC-UPLOAD-005 | 空文件上传 | 高 | 边界测试 |
| TC-UPLOAD-006 | 超大文件上传 | 高 | 边界测试 |
| TC-UPLOAD-007 | 无效格式文件上传 | 高 | 异常测试 |
| TC-UPLOAD-008 | 损坏/不完整文件上传 | 中 | 异常测试 |
| TC-UPLOAD-009 | 拖拽上传功能 | 中 | UI 测试 |
| TC-UPLOAD-010 | 连续多次上传 | 中 | 稳定性测试 |

---

### TC-UPLOAD-001: 有效 MP4 视频上传

**测试目标:** 验证系统能正确处理有效 MP4 视频文件上传

**前置条件:**
- 服务器已启动
- 有有效的 MP4 测试文件 (5-50MB)

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 打开主页 `http://localhost:8000` | 页面正常显示，上传区域可见 |
| 2 | 点击上传区域或拖放 MP4 文件 | 文件选择对话框打开/拖拽效果显示 |
| 3 | 选择有效 MP4 文件 | 文件信息显示: 文件名、大小、视频图标 |
| 4 | 点击「开始处理」按钮 | 按钮变为「上传中...」，显示加载动画 |
| 5 | 等待上传完成 | 显示成功通知:「文件已选择」 |
| 6 | 检查 API 响应 | `POST /api/upload` 返回 200 OK |

**API 测试 (curl):**
```powershell
# 使用 curl 测试上传接口
curl -X POST "http://localhost:8000/api/upload" ^
  -H "accept: application/json" ^
  -H "Content-Type: multipart/form-data" ^
  -F "file=@test_files\test_valid.mp4"
```

**预期 API 响应:**
```json
{
  "success": true,
  "task_id": "uuid-string",
  "filename": "test_valid.mp4",
  "file_size": 52428800,
  "is_video": true
}
```

**检查点:**
- [ ] 上传进度正确显示
- [ ] 文件大小计算准确
- [ ] 任务 ID 正确生成
- [ ] 数据库/内存中任务记录正确

---

### TC-UPLOAD-002: 有效 MP3 音频上传

**测试目标:** 验证系统能正确处理音频文件上传

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 上传有效 MP3 文件 | 文件成功上传 |
| 2 | 检查文件类型识别 | `is_video: false` |
| 3 | 查看界面显示 | 显示音频图标而非视频图标 |

**API 验证:**
```powershell
curl -X POST "http://localhost:8000/api/upload" ^
  -F "file=@test_files\test_valid.mp3"
```

**检查点:**
- [ ] 音频文件正确识别
- [ ] 后续处理流程支持音频输入
- [ ] 无视频相关功能错误

---

### TC-UPLOAD-005: 空文件上传

**测试目标:** 验证系统对空文件的正确拒绝

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 创建 0 字节的 MP4 文件 | `test_files\test_empty.mp4` (0KB) |
| 2 | 尝试上传该文件 | 上传失败 |
| 3 | 查看错误提示 | 显示明确的错误信息 |

**预期错误响应:**
```json
{
  "detail": "文件内容为空或无效"
}
```

**检查点:**
- [ ] 空文件被正确拒绝
- [ ] 错误信息用户友好
- [ ] 无异常堆栈暴露

---

### TC-UPLOAD-006: 超大文件上传

**测试目标:** 验证系统对文件大小限制的正确处理

**配置参考:** (`web/config.py:31`)
```python
MAX_FILE_SIZE: int = 500 * 1024 * 1024  # 500MB
```

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 准备 >500MB 的视频文件 | 创建或使用现有大文件 |
| 2 | 尝试上传 | 上传过程中或开始时被拒绝 |
| 3 | 检查错误码 | HTTP 400 Bad Request |
| 4 | 查看错误信息 | 明确提示文件过大及限制大小 |

**预期错误响应:**
```json
{
  "detail": "文件过大。最大允许: 500 MB"
}
```

**检查点:**
- [ ] 文件在上传过程中被及时拒绝 (不是完全上传后才拒绝)
- [ ] 临时文件被正确清理
- [ ] 进度条正确回滚

---

### TC-UPLOAD-007: 无效格式文件上传

**测试目标:** 验证系统对不支持格式的正确拒绝

**支持格式参考:** (`web/config.py:23-29`)
```python
SUPPORTED_AUDIO_FORMATS = [".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg", ".wma"]
SUPPORTED_VIDEO_FORMATS = [".mp4", ".mov", ".avi", ".mkv", ".flv", ".wmv", ".webm", ".m4v"]
```

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 准备文本文件 `test_invalid.txt` | 内容任意 |
| 2 | 尝试上传 | 立即被拒绝 |
| 3 | 检查错误码 | HTTP 400 |
| 4 | 查看支持格式列表 | 错误信息中列出支持的格式 |

**测试扩展 - 边缘格式:**
- `.exe` - 可执行文件
- `.zip` - 压缩文件
- `.pdf` - 文档文件
- `.png`/`.jpg` - 图片文件

**预期错误响应:**
```json
{
  "detail": "不支持的文件格式: .txt。支持的格式: .mp3, .wav, .mp4, .mov..."
}
```

---

## 3. 测试字幕生成

### 3.1 测试用例总览

| 测试ID | 测试项 | 优先级 | 测试类型 |
|--------|--------|--------|----------|
| TC-GEN-001 | 单语字幕生成 (中文) | 高 | 功能测试 |
| TC-GEN-002 | 单语字幕生成 (英文) | 高 | 功能测试 |
| TC-GEN-003 | 自动语言检测 | 高 | 功能测试 |
| TC-GEN-004 | 中英双语字幕生成 | 高 | 功能测试 |
| TC-GEN-005 | 不同模型对比 (tiny/base/small) | 中 | 性能测试 |
| TC-GEN-006 | 断句准确性 | 中 | 功能测试 |
| TC-GEN-007 | 时间轴准确性 | 高 | 功能测试 |
| TC-GEN-008 | 静音/空白片段处理 | 中 | 边界测试 |
| TC-GEN-009 | 长音频处理 (>30分钟) | 中 | 性能测试 |
| TC-GEN-010 | 进度显示完整性 | 高 | UI 测试 |

---

### TC-GEN-001: 单语字幕生成 (中文)

**测试目标:** 验证中文语音识别和字幕生成功能

**测试文件准备:**
- 包含清晰中文语音的视频/音频 (1-5分钟)
- 内容: 新闻播报、演讲、对话等不同场景

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 上传中文视频文件 | 上传成功，获得 task_id |
| 2 | 选择选项: 模型=base, 语言=中文, 格式=SRT | 选项正确保存 |
| 3 | 点击「开始处理」 | 处理启动，WebSocket 连接建立 |
| 4 | 观察处理阶段 | 阶段依次: 提取音频→加载模型→语音识别→生成字幕→导出 |
| 5 | 等待完成 | 状态变为「已完成」，进度 100% |
| 6 | 查看生成的字幕 | 包含中文文本，时间轴合理 |

**关键代码位置分析:**

处理流程 (`web/processor.py:253-355`):
```python
def _process_file_sync(self, task: ProcessingTask):
    # 1. 提取音频 (视频文件)
    audio_path = self._extract_audio_sync(str(input_path), task)
    
    # 2. 语音识别
    recognition_result = self._recognize_sync(
        audio_path=audio_path,
        language=language,  # 'zh'
        model_name=model_name,
        task=task,
    )
    
    # 3. 生成字幕文档
    segments = recognition_result.get('segments', [])
    
    # 4. 导出字幕文件
    output_files = self._export_subtitles_sync(...)
```

**检查点:**
- [ ] 所有中文文字准确识别 (允许合理误差)
- [ ] 时间轴与语音同步 (误差 < 0.5秒)
- [ ] 标点符号正确添加
- [ ] 段落划分合理

---

### TC-GEN-003: 自动语言检测

**测试目标:** 验证 Whisper 的自动语言检测功能

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 上传中文视频 | - |
| 2 | 选择: 语言=「自动检测」 | - |
| 3 | 开始处理 | - |
| 4 | 检查日志输出 | 显示「检测到语言: zh」 |
| 5 | 查看生成的字幕 | 正确识别为中文 |

**多语言测试矩阵:**

| 测试文件 | 预期检测结果 | 验证方法 |
|----------|--------------|----------|
| 中文语音视频 | `zh` | 日志检查 |
| 英文语音视频 | `en` | 日志检查 |
| 日文语音视频 | `ja` | 日志检查 |
| 混合语言 (中+英) | 主要语言 | 日志检查 |

**关键代码 (`web/processor.py:104`):**
```python
detected_language = result.get('language', 'auto')
task.add_log(f"检测到语言: {detected_language}", "INFO")
```

**检查点:**
- [ ] 中文正确检测为 `zh`
- [ ] 英文正确检测为 `en`
- [ ] 检测结果在日志中显示
- [ ] 检测结果用于后续处理

---

### TC-GEN-004: 中英双语字幕生成

**测试目标:** 验证双语字幕生成和翻译功能

**前置条件:**
- 确认翻译模块可用 (`test_web_features.py` 中的测试)

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 上传中文视频 | 上传成功 |
| 2 | 勾选「中英双语字幕」选项 | 选项被选中 |
| 3 | 开始处理 | 显示「翻译中...」阶段 |
| 4 | 检查日志 | 显示「开始生成双语字幕...」 |
| 5 | 查看生成的字幕 | 每段包含中文和英文 |
| 6 | 检查字幕格式 | `text_zh` 和 `text_en` 字段存在 |

**关键代码 (`web/processor.py:178-200`):**
```python
def _generate_bilingual_sync(self, segments, source_language, task):
    from subtitle_translator import translate_segments_with_default
    
    task.update_stage(ProcessingStage.TRANSLATING, "翻译中...", 60)
    
    translated_segments = translate_segments_with_default(
        segments=segments,
        source_language=source_language,
        target_language='en',  # 或 'zh'
    )
    return translated_segments, True
```

**字幕数据结构验证:**
```json
{
  "segments": [
    {
      "id": 0,
      "start": 0.0,
      "end": 3.5,
      "text": "你好世界",
      "text_zh": "你好世界",
      "text_en": "Hello World",
      "is_bilingual": true
    }
  ]
}
```

**检查点:**
- [ ] 翻译阶段正确显示
- [ ] 双语字幕正确生成
- [ ] 中英文对应正确
- [ ] 双语标识 `is_bilingual: true`

---

### TC-GEN-007: 时间轴准确性

**测试目标:** 验证生成的字幕时间轴与语音同步

**测试方法:**

1. **准备带时间戳的测试素材**
   - 使用已知时间点的语音片段
   - 例如: 在第1秒说「开始」，第5秒说「结束」

2. **手动校准验证**
   - 播放视频，观察字幕出现时间
   - 记录每段字幕的实际显示时间

3. **自动化检查 (使用测试脚本)**

```python
# 时间轴准确性检查脚本示例
def verify_timing_accuracy(segments, expected_timings):
    """
    验证时间轴准确性
    segments: 生成的字幕段
    expected_timings: 预期时间点列表
    """
    errors = []
    tolerance = 0.5  # 允许 0.5 秒误差
    
    for i, (actual, expected) in enumerate(zip(segments, expected_timings)):
        start_error = abs(actual.start - expected['start'])
        end_error = abs(actual.end - expected['end'])
        
        if start_error > tolerance:
            errors.append(f"段{i}: 开始时间误差 {start_error:.2f}s")
        if end_error > tolerance:
            errors.append(f"段{i}: 结束时间误差 {end_error:.2f}s")
    
    return errors
```

**验收标准:**
- 时间误差 ≤ 0.5 秒为合格
- 连续字幕间无重叠或过长间隔
- 字幕开始时间与语音开始时间匹配

---

## 4. 测试字幕编辑

### 4.1 测试用例总览

| 测试ID | 测试项 | 优先级 | 测试类型 |
|--------|--------|--------|----------|
| TC-EDIT-001 | 字幕文本修改 | 高 | 功能测试 |
| TC-EDIT-002 | 时间轴调整 | 高 | 功能测试 |
| TC-EDIT-003 | 字幕合并 | 高 | 功能测试 |
| TC-EDIT-004 | 字幕拆分 | 高 | 功能测试 |
| TC-EDIT-005 | 字幕删除 | 中 | 功能测试 |
| TC-EDIT-006 | 撤销/重做功能 | 高 | 功能测试 |
| TC-EDIT-007 | 时间批量移位 | 中 | 功能测试 |
| TC-EDIT-008 | 实时样式预览 | 中 | UI 测试 |
| TC-EDIT-009 | 字幕搜索 | 中 | 功能测试 |
| TC-EDIT-010 | 保存与重新加载 | 高 | 功能测试 |

---

### TC-EDIT-001: 字幕文本修改

**测试目标:** 验证字幕文本编辑功能

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 处理完成后点击「编辑字幕」 | 进入编辑器页面 `/editor?task_id=xxx` |
| 2 | 等待字幕加载 | 字幕列表显示 |
| 3 | 双击某条字幕文本 | 进入编辑模式 (textarea 显示) |
| 4 | 修改文字内容 | 可输入任意文字 |
| 5 | 点击其他区域或按 Enter | 退出编辑模式，显示新文本 |
| 6 | 检查历史记录 | 可撤销此操作 |

**关键代码 (`web/static/js/editor.js:623-670`):**
```javascript
startEditing(index) {
    // 显示 textarea，隐藏 display
    display.classList.add('hidden');
    textarea.classList.remove('hidden');
    textarea.focus();
}

finishEditing() {
    // 保存修改
    if (newText !== this.subtitles[this.editingIndex].text) {
        this.saveState();  // 保存历史
        this.subtitles[this.editingIndex].text = newText;
    }
}
```

**检查点:**
- [ ] 双击正确进入编辑模式
- [ ] 文本修改正确保存
- [ ] 编辑模式下可取消 (按 Escape)
- [ ] 修改后历史记录可用

---

### TC-EDIT-002: 时间轴调整

**测试目标:** 验证开始/结束时间的修改功能

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 定位到某条字幕的「开始时间」输入框 | 显示格式如 `00:00:02.500` |
| 2 | 修改为新时间 `00:00:05.000` | 输入框接受修改 |
| 3 | 点击其他区域 (失去焦点) | 时间被解析并保存 |
| 4 | 检查字幕列表 | 该条字幕的开始时间已更新 |
| 5 | 输入无效格式 `abc` | 显示错误提示，恢复原值 |

**支持的时间格式:**
- `00:00:05.000` - 完整格式
- `00:05.000` - 省略小时
- `5.0` - 仅秒数
- `5` - 整数秒

**关键代码 (`web/static/js/editor.js:1295-1323`):**
```javascript
parseTime(timeStr) {
    if (timeStr.includes(':')) {
        const parts = timeStr.split(':');
        // 解析 HH:MM:SS.sss 或 MM:SS.sss
    }
    return parseFloat(timeStr);
}
```

**检查点:**
- [ ] 多种时间格式正确解析
- [ ] 无效格式正确拒绝
- [ ] 时间修改后顺序仍正确 (开始 < 结束)
- [ ] 修改后可撤销

---

### TC-EDIT-003: 字幕合并

**测试目标:** 验证多条字幕合并功能

**测试方法 1: 多选合并**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 勾选第1、2、3条字幕 | 三条被选中，高亮显示 |
| 2 | 点击「合并选中」按钮 | 按钮可用 (选中≥2条) |
| 3 | 确认合并 | 三条合并为一条 |
| 4 | 检查结果: | - |
|   | 文本内容 | 三条文本用空格连接 |
|   | 时间轴 | 开始=第一条开始，结束=第三条结束 |
|   | 条数 | 总条数减少2 |

**测试方法 2: 相邻合并 (与下一条合并)**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 点击某条字幕的「合并」图标 | 与下一条合并 |
| 2 | 检查结果 | 两条合并为一条 |

**关键代码 (`web/static/js/editor.js:723-758`):**
```javascript
mergeSelectedSubtitles() {
    const sortedIndices = Array.from(this.selectedIndices).sort();
    const firstIndex = sortedIndices[0];
    const lastIndex = sortedIndices[sortedIndices.length - 1];
    
    // 文本合并
    const mergedText = sortedIndices
        .map(i => this.subtitles[i].text)
        .join(' ');
    
    // 时间轴合并
    this.subtitles[firstIndex].text = mergedText;
    this.subtitles[firstIndex].end = this.subtitles[lastIndex].end;
    
    // 删除多余条目
    for (let i = sortedIndices.length - 1; i > 0; i--) {
        this.subtitles.splice(sortedIndices[i], 1);
    }
}
```

**检查点:**
- [ ] 非连续选择正确拒绝
- [ ] 文本正确拼接
- [ ] 时间轴正确合并
- [ ] 合并后可撤销

---

### TC-EDIT-004: 字幕拆分

**测试目标:** 验证单条字幕拆分为两条的功能

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 点击某条字幕的「拆分」图标 | 拆分模态框显示 |
| 2 | 查看当前时间范围 | 显示如 `00:00:02.000 - 00:00:10.000` |
| 3 | 输入拆分时间点 `00:00:06.000` | 输入框接受 |
| 4 | 点击「确认拆分」 | 执行拆分 |
| 5 | 检查结果: | - |
|   | 第一条字幕 | 开始=原开始，结束=拆分时间 |
|   | 第二条字幕 | 开始=拆分时间，结束=原结束 |
|   | 文本分配 | 按时间比例智能断句 |

**智能断句逻辑 (`web/static/js/editor.js:795-869`):**
```javascript
confirmSplitSubtitle() {
    // 计算文本分割位置
    const duration = sub.end - sub.start;
    const ratio = (splitSeconds - sub.start) / duration;
    const splitPos = Math.floor(sub.text.length * ratio);
    
    // 寻找最近的标点符号
    const punctuations = ['。', '！', '？', '，', '.', '!', '?', ',', ' '];
    // 向前/向后查找最近的标点
}
```

**边界测试:**
- 拆分时间 = 开始时间 → 拒绝
- 拆分时间 = 结束时间 → 拒绝
- 拆分时间超出范围 → 拒绝
- 文本为空 → 拒绝

**检查点:**
- [ ] 模态框正确显示当前时间范围
- [ ] 无效时间正确拒绝
- [ ] 文本智能断句 (标点处优先)
- [ ] 拆分后可撤销

---

### TC-EDIT-006: 撤销/重做功能

**测试目标:** 验证编辑历史记录和回滚功能

**测试场景:**

```
初始状态:  [字幕1] [字幕2] [字幕3]   (历史: [S0], 指针: 0)

操作1: 修改字幕1文本
状态:      [字幕1'] [字幕2] [字幕3]   (历史: [S0, S1], 指针: 1)

操作2: 合并字幕2和3
状态:      [字幕1'] [字幕2+3]        (历史: [S0, S1, S2], 指针: 2)

操作3: 撤销 (Ctrl+Z)
状态:      [字幕1'] [字幕2] [字幕3]   (历史: [S0, S1, S2], 指针: 1)

操作4: 撤销 (Ctrl+Z)
状态:      [字幕1] [字幕2] [字幕3]    (历史: [S0, S1, S2], 指针: 0)

操作5: 重做 (Ctrl+Y)
状态:      [字幕1'] [字幕2] [字幕3]   (历史: [S0, S1, S2], 指针: 1)
```

**测试步骤:**

| 步骤 | 操作 | 撤销按钮 | 重做按钮 | 预期结果 |
|------|------|----------|----------|----------|
| 1 | 初始状态 | 禁用 | 禁用 | - |
| 2 | 修改一条字幕 | 启用 | 禁用 | - |
| 3 | 点击「撤销」 | 禁用 | 启用 | 文本恢复原值 |
| 4 | 点击「重做」 | 启用 | 禁用 | 文本恢复修改后 |
| 5 | 连续3次修改 | 启用 | 禁用 | - |
| 6 | 连续3次撤销 | 禁用 | 启用 | 完全恢复 |
| 7 | 新操作后重做 | 启用 | 禁用 | 重做历史被清除 |

**关键代码 (`web/static/js/editor.js:910-938`):**
```javascript
saveState() {
    // 截断当前指针之后的历史
    this.history = this.history.slice(0, this.historyIndex + 1);
    // 保存当前状态
    this.history.push(JSON.parse(JSON.stringify(this.subtitles)));
    this.historyIndex = this.history.length - 1;
}

undo() {
    if (this.historyIndex > 0) {
        this.historyIndex--;
        this.subtitles = JSON.parse(JSON.stringify(this.history[this.historyIndex]));
    }
}

redo() {
    if (this.historyIndex < this.history.length - 1) {
        this.historyIndex++;
        this.subtitles = JSON.parse(JSON.stringify(this.history[this.historyIndex]));
    }
}
```

**检查点:**
- [ ] 按钮状态正确反映历史位置
- [ ] 撤销正确恢复之前状态
- [ ] 重做正确恢复已撤销的操作
- [ ] 新操作后重做历史被清除
- [ ] 历史深度合理 (建议至少20步)

---

## 5. 测试导出下载

### 5.1 测试用例总览

| 测试ID | 测试项 | 优先级 | 测试类型 |
|--------|--------|--------|----------|
| TC-EXPORT-001 | SRT 格式导出 | 高 | 功能测试 |
| TC-EXPORT-002 | ASS 格式导出 | 高 | 功能测试 |
| TC-EXPORT-003 | VTT 格式导出 | 高 | 功能测试 |
| TC-EXPORT-004 | 自定义字体样式 | 中 | 功能测试 |
| TC-EXPORT-005 | 字体颜色设置 | 中 | 功能测试 |
| TC-EXPORT-006 | 字幕位置设置 | 中 | 功能测试 |
| TC-EXPORT-007 | 描边样式设置 | 中 | 功能测试 |
| TC-EXPORT-008 | 多格式同时导出 | 高 | 功能测试 |
| TC-EXPORT-009 | 编辑后重新导出 | 高 | 功能测试 |
| TC-EXPORT-010 | 下载文件名正确性 | 中 | 功能测试 |

---

### TC-EXPORT-001: SRT 格式导出

**测试目标:** 验证 SRT 格式字幕的正确生成

**SRT 格式规范:**
```
1
00:00:01,000 --> 00:00:04,000
第一行字幕文本

2
00:00:04,500 --> 00:00:08,000
第二行字幕文本
```

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 处理完成或编辑完成 | - |
| 2 | 在主页或编辑器选择导出 SRT | - |
| 3 | 点击下载 | 文件开始下载 |
| 4 | 打开下载的 SRT 文件 | 格式符合规范 |

**格式验证要点:**
- 序号从1开始，连续递增
- 时间格式: `HH:MM:SS,mmm` (逗号分隔毫秒)
- 时间箭头: ` --> ` (空格+箭头+空格)
- 每行字幕后有空行
- 文件编码: UTF-8 (建议带 BOM)

**关键代码 (`web/static/js/editor.js:1174-1185`):**
```javascript
formatTimeSRT(seconds) {
    const hrs = Math.floor(seconds / 3600);
    const mins = Math.floor((seconds % 3600) / 60);
    const secs = Math.floor(seconds % 60);
    const ms = Math.floor((seconds % 1) * 1000);
    // 注意: SRT 使用逗号分隔毫秒
    return `${hrs.toString().padStart(2, '0')}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')},${ms.toString().padStart(3, '0')}`;
}
```

**后端导出 (`subtitle_exporter.py`):**
```python
def export_to_srt(self, document: SubtitleDocument, output_path: str) -> str:
    # 实现 SRT 格式生成
    pass
```

**检查点:**
- [ ] 时间格式正确 (逗号分隔毫秒)
- [ ] 序号连续
- [ ] 文件可被播放器识别
- [ ] 中文字符正确显示

---

### TC-EXPORT-002: ASS 格式导出 (带样式)

**测试目标:** 验证 ASS 格式及样式设置的正确导出

**ASS 格式结构:**
```
[Script Info]
Title: Subtitles
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, ...
Style: Default,Microsoft YaHei,48,&H00FFFFFF,&H000000FF,...

[Events]
Format: Layer, Start, End, Style, ...
Dialogue: 0,0:00:01.00,0:00:04.00,Default,,0,0,0,,字幕文本
```

**样式设置测试矩阵:**

| 设置项 | 测试值 | 预期效果 |
|--------|--------|----------|
| 字体大小 | 24, 48, 72 | ASS 中 `Fontsize` 对应值 |
| 字体颜色 | #FF0000 (红) | 转换为 `&H000000FF` (BGR 顺序) |
| 描边颜色 | #00FF00 (绿) | 转换为 `&H0000FF00` |
| 描边宽度 | 0, 2, 4 | `Outline` 字段值 |
| 位置 | 底部/居中/顶部 | `Alignment` = 2/5/8 |
| 边距 | 20, 40, 60 | `MarginV` 字段值 |

**关键代码 - 颜色转换 (`web/static/js/editor.js:1008-1020`):**
```javascript
hexToAssColor(hexColor, alpha = "00") {
    hexColor = hexColor.trim().replace('#', '');
    // RGB 转 BGR (ASS 格式使用 BGR 顺序)
    const r = hexColor.substring(0, 2);
    const g = hexColor.substring(2, 4);
    const b = hexColor.substring(4, 6);
    // 格式: &HAABBGGRR
    return `&H${alpha}${b}${g}${r}`;
}
```

**对齐映射:**
```javascript
const alignmentMap = { 'bottom': 2, 'middle': 5, 'top': 8 };
```

**检查点:**
- [ ] 颜色正确转换 (RGB → BGR)
- [ ] 位置正确映射
- [ ] 所有样式字段正确写入
- [ ] ASS 文件可被播放器正确渲染样式

---

### TC-EXPORT-003: VTT 格式导出

**测试目标:** 验证 WebVTT 格式导出

**VTT 格式特点:**
- 以 `WEBVTT` 开头
- 时间格式: `HH:MM:SS.mmm` (点分隔毫秒)
- 时间箭头: ` --> `
- 支持简单样式标记

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 选择导出 VTT 格式 | - |
| 2 | 下载并打开文件 | 第一行是 `WEBVTT` |
| 3 | 检查时间格式 | 使用点号分隔毫秒: `00:00:05.000` |

**与 SRT 对比:**
```
SRT:  00:00:01,000 --> 00:00:04,000  (逗号)
VTT:  00:00:01.000 --> 00:00:04.000  (点号)
```

**关键代码 (`web/static/js/editor.js:1279-1284`):**
```javascript
formatTimeVTT(seconds) {
    // 注意: VTT 使用点号分隔毫秒
    return `${hrs}:${mins}:${secs}.${ms}`;
}
```

---

### TC-EXPORT-004 至 TC-EXPORT-007: 样式设置综合测试

**测试场景:** 实时预览 + 导出验证

**样式面板位置 (`web/templates/editor.html`):**
```
左侧面板
├── 样式设置
│   ├── 字体大小: [48] px
│   ├── 字体颜色: [■ #FFFFFF]
│   ├── 描边颜色: [■ #000000]
│   ├── 描边宽度: [2] px
│   ├── 字幕位置: [底部 ▼]
│   └── 垂直边距: [40] px
└── 预览文本
    └── [示例字幕文本]  (实时应用样式)
```

**实时预览验证 (`web/static/js/editor.js:141-176`):**
```javascript
updateStylePreview() {
    // 更新预览文本样式
    previewText.style.fontSize = `${scaledFontSize}px`;
    previewText.style.color = fontColor;
    previewText.style.textShadow = `...`;  // 模拟描边
    
    // 更新叠加层位置
    subtitleOverlay.style.bottom = `${marginV + 50}px`;  // 底部
    // 或
    subtitleOverlay.style.top = `${marginV + 10}px`;     // 顶部
}
```

**测试步骤:**

| 步骤 | 操作 | 实时预览 | 导出 ASS 验证 |
|------|------|----------|---------------|
| 1 | 字体大小改为 72 | 预览文本变大 | `Fontsize: 72` ✓ |
| 2 | 字体颜色改为红色 | 预览文本变红 | `PrimaryColour: &H000000FF` ✓ |
| 3 | 位置改为「顶部」 | 预览文本移到顶部 | `Alignment: 8` ✓ |
| 4 | 描边宽度改为 4 | 预览描边变粗 | `Outline: 4` ✓ |
| 5 | 导出 ASS 文件 | - | 播放器中样式正确显示 |

**检查点:**
- [ ] 所有样式修改实时反映在预览区
- [ ] 样式参数正确传递到后端
- [ ] 导出的 ASS 文件包含所有样式设置
- [ ] 播放器中正确渲染样式

---

## 6. 测试字幕硬嵌入

### 6.1 测试用例总览

| 测试ID | 测试项 | 优先级 | 测试类型 |
|--------|--------|--------|----------|
| TC-EMBED-001 | 基本字幕嵌入 | 高 | 功能测试 |
| TC-EMBED-002 | 双语字幕嵌入 | 高 | 功能测试 |
| TC-EMBED-003 | 自定义样式嵌入 | 中 | 功能测试 |
| TC-EMBED-004 | GPU 加速嵌入 | 中 | 性能测试 |
| TC-EMBED-005 | 不同质量预设 | 中 | 功能测试 |
| TC-EMBED-006 | 长视频嵌入 (>10min) | 中 | 稳定性测试 |
| TC-EMBED-007 | 输出视频验证 | 高 | 功能测试 |
| TC-EMBED-008 | 错误处理 (无 FFmpeg) | 高 | 异常测试 |

---

### TC-EMBED-001: 基本字幕嵌入

**测试目标:** 验证字幕成功烧录到视频中

**前置条件:**
- FFmpeg 已安装并在 PATH 中
- 有有效的视频文件和字幕文件

**配置选项:**
- 勾选「硬嵌入字幕到视频」
- 选择质量预设: 低/中/高/无损
- GPU 加速: 可选 (需要 NVIDIA GPU + CUDA)

**处理流程 (`web/processor.py:202-251`):**
```python
def _embed_subtitles_sync(self, video_path, subtitle_path, output_path, task, options):
    from subtitle_embedder import SubtitleEmbedder, create_embedding_config_from_style
    
    task.update_stage(ProcessingStage.EMBEDDING, "嵌入字幕中...", 85)
    
    # 创建嵌入配置
    config = create_embedding_config_from_style(style, use_gpu=options.get('embed_gpu', False))
    
    # 执行嵌入
    embedder = SubtitleEmbedder()
    result = embedder.embed_subtitles(
        video_path=video_path,
        subtitle_path=subtitle_path,
        output_path=output_path,
        config=config,
    )
    
    return output_path if result.get('success') else None
```

**FFmpeg 命令分析 (`subtitle_embedder.py`):**
```bash
# 基本 ASS 字幕嵌入 (CPU)
ffmpeg -i input.mp4 -vf "subtitles=subtitle.ass" -c:v libx264 output.mp4

# 带样式的 ASS 嵌入
ffmpeg -i input.mp4 -vf "ass=subtitle.ass" output.mp4

# GPU 加速 (NVIDIA)
ffmpeg -hwaccel cuda -i input.mp4 -vf "subtitles=subtitle.ass" -c:v h264_nvenc output.mp4
```

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 上传视频文件 | - |
| 2 | 勾选「硬嵌入字幕到视频」 | 选项启用 |
| 3 | 选择质量:「高」 | - |
| 4 | 开始处理 | 进度显示「嵌入字幕中...」(85%阶段) |
| 5 | 等待完成 | 生成 `_subtitled.mp4` 文件 |
| 6 | 下载并播放输出视频 | 字幕直接显示在视频上 |

**质量预设对比:**

| 预设 | CRF 值 | 预期文件大小 | 适用场景 |
|------|--------|--------------|----------|
| 低质量 | 28 | ~50% 原大小 | 预览、网络传输 |
| 中等 | 23 | ~70% 原大小 | 平衡选择 |
| 高质量 | 18 | ~90% 原大小 | 专业制作 |
| 无损 | 0 | 很大 | 归档保留 |

**检查点:**
- [ ] 嵌入阶段正确显示
- [ ] 输出视频文件存在且可播放
- [ ] 字幕永久显示在视频上
- [ ] 音视频同步正常
- [ ] 无明显画质损失 (高质量预设)

---

### TC-EMBED-002: 双语字幕嵌入

**测试目标:** 验证双语字幕在嵌入视频中的正确显示

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 上传中文视频 | - |
| 2 | 勾选「中英双语字幕」+「硬嵌入」 | 两个选项都勾选 |
| 3 | 开始处理 | - |
| 4 | 检查字幕文件生成 | 生成双语 ASS 字幕 |
| 5 | 检查嵌入过程 | 使用双语字幕嵌入 |
| 6 | 播放输出视频 | 显示两行字幕 (中文在上，英文在下) |

**双语字幕 ASS 格式:**
```
Dialogue: 0,0:00:01.00,0:00:04.00,Default,,0,0,0,,你好世界\NHello World
```
- `\N` = ASS 格式中的换行符
- 中文在上，英文在下 (或根据设置)

**检查点:**
- [ ] 双语字幕正确生成
- [ ] 两行字幕都显示在视频中
- [ ] 字体大小比例合适 (英文可稍小)
- [ ] 对齐方式正确

---

### TC-EMBED-008: 错误处理测试

**测试场景 1: FFmpeg 未安装**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 临时移除 FFmpeg 或修改 PATH | - |
| 2 | 尝试嵌入字幕 | 处理失败 |
| 3 | 检查错误信息 | 明确提示「FFmpeg 未安装」 |
| 4 | 检查日志 | 详细错误信息记录 |

**测试场景 2: 字幕文件不存在**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | (模拟) 字幕文件生成失败 | - |
| 2 | 尝试嵌入 | 检测到缺少字幕文件 |
| 3 | 错误提示 | 明确但友好的错误信息 |

**关键代码 (`subtitle_embedder.py`):**
```python
class SubtitleEmbedder:
    def __init__(self):
        # 检查 FFmpeg
        self.ffmpeg_path = shutil.which('ffmpeg')
        if not self.ffmpeg_path:
            raise RuntimeError("FFmpeg not found. Please install FFmpeg.")
    
    def embed_subtitles(self, ...):
        # 执行嵌入并捕获错误
        try:
            result = subprocess.run(cmd, ...)
        except Exception as e:
            return {'success': False, 'error': str(e)}
```

**检查点:**
- [ ] FFmpeg 缺失时明确提示
- [ ] 嵌入失败时任务状态正确更新
- [ ] 错误信息不暴露敏感信息
- [ ] 可重新尝试嵌入

---

## 7. 测试批量处理与 WebSocket

### 7.1 测试用例总览

| 测试ID | 测试项 | 优先级 | 测试类型 |
|--------|--------|--------|----------|
| TC-BATCH-001 | 多文件批量上传 | 高 | 功能测试 |
| TC-BATCH-002 | 批量处理进度显示 | 高 | UI 测试 |
| TC-BATCH-003 | 批量处理结果统计 | 高 | 功能测试 |
| TC-WS-001 | WebSocket 连接建立 | 高 | 功能测试 |
| TC-WS-002 | 实时进度推送 | 高 | 功能测试 |
| TC-WS-003 | 任务状态变更通知 | 高 | 功能测试 |
| TC-WS-004 | 日志实时推送 | 中 | 功能测试 |
| TC-WS-005 | 连接断开与重连 | 中 | 稳定性测试 |
| TC-WS-006 | 多任务广播 | 中 | 功能测试 |
| TC-LOG-001 | 日志输出完整性 | 中 | 功能测试 |
| TC-LOG-002 | 日志级别区分 | 中 | 功能测试 |

---

### TC-BATCH-001: 多文件批量上传

**测试目标:** 验证批量上传页面的多文件处理能力

**测试页面:** `http://localhost:8000/batch`

**批量上传 API (`web/server.py:190-258`):**
```python
@app.post("/api/upload/batch")
async def upload_batch(files: List[UploadFile] = File(...)):
    # 遍历处理每个文件
    for file in files:
        # 检查格式
        if not settings.is_supported_format(file_ext):
            errors.append(...)
            continue
        
        # 保存文件
        # ...
    
    # 创建批量任务
    task = task_manager.create_task(
        input_files=[f["path"] for f in saved_files],
        metadata={'is_batch': True, 'total_files': len(saved_files)}
    )
    
    return {
        "success": True,
        "task_id": task.task_id,
        "total_files": len(saved_files),
        "files": saved_files,
        "errors": errors,  # 部分失败的文件
    }
```

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 打开批量处理页面 | 显示多文件上传区域 |
| 2 | 选择 3-5 个有效视频 | 文件列表显示所有选中文件 |
| 3 | 包含 1 个无效文件 (.txt) | 无效文件被标记或过滤 |
| 4 | 点击「上传」 | 显示上传进度 |
| 5 | 检查 API 响应 | `success: true`, `errors` 包含无效文件信息 |
| 6 | 检查任务元数据 | `is_batch: true`, `total_files: 有效数量` |

**边界测试:**
- 最大文件数限制? (检查配置)
- 同名文件处理
- 不同格式混合上传

**检查点:**
- [ ] 多文件同时选择支持
- [ ] 无效文件正确过滤并提示
- [ ] 批量任务正确创建
- [ ] 部分失败不影响其他文件

---

### TC-WS-001 至 TC-WS-004: WebSocket 实时通信

**WebSocket 架构 (`web/websocket_manager.py`):**

```
客户端 (浏览器)                    服务器 (FastAPI)
     |                                  |
     |  1. 连接 /ws/{task_id}          |
     | -------------------------------> |
     |                                  |
     |  2. 接收初始状态                 |
     | <------------------------------- |
     |      {type: 'task_progress', ...}|
     |                                  |
     |  3. 处理中持续接收               |
     | <------------------------------- |
     |      {type: 'task_log', ...}    |
     |      {type: 'task_progress', ...}|
     |                                  |
     |  4. 完成/失败时接收              |
     | <------------------------------- |
     |      {type: 'task_status', ...} |
     |                                  |
```

**支持的连接类型:**
1. `ws://localhost:8000/ws/{task_id}` - 单任务专属连接
2. `ws://localhost:8000/ws` - 广播连接 (所有任务列表)

**消息类型 (`web/websocket_manager.py`):**

| 消息类型 | 用途 | 触发时机 |
|----------|------|----------|
| `task_progress` | 进度更新 | 阶段变化、百分比更新 |
| `task_status` | 状态变更 | 完成/失败/取消 |
| `task_log` | 单条日志 | 每次 add_log |
| `task_list` | 任务列表广播 | 定时或任务变化 |
| `pong` | 心跳响应 | 收到 ping |

**关键代码 - 客户端 (`web/static/js/app.js:161-201`):**
```javascript
connectWebSocket() {
    const wsUrl = `ws://${window.location.host}/ws/${this.taskId}`;
    this.ws = new WebSocket(wsUrl);

    this.ws.onmessage = (event) => {
        const message = JSON.parse(event.data);
        this.handleWebSocketMessage(message);
    };
}

handleWebSocketMessage(message) {
    switch (message.type) {
        case 'task_progress':
            this.updateProgressUI(message.data);
            break;
        case 'task_status':
            this.handleStatusChange(message.data);
            break;
        case 'task_log':
            this.addLog(message.data);
            break;
    }
}
```

**关键代码 - 服务端 (`web/websocket_manager.py`):**
```python
class WebSocketManager:
    async def connect(self, websocket: WebSocket, task_id: str):
        await websocket.accept()
        # 注册到连接池
    
    async def send_task_progress(self, task: ProcessingTask):
        # 构建进度消息
        message = WSMessage(
            type="task_progress",
            task_id=task.task_id,
            data={
                "status": task.status.value,
                "progress": {
                    "stage": task.progress.current_stage.value,
                    "stage_name": task.progress.stage_name,
                    "progress": task.progress.progress_percent,
                    "message": task.progress.current_message,
                    "logs": task.progress.recent_logs,
                },
                "duration": task.duration,
            }
        )
        # 广播给该任务的所有连接
```

**TC-WS-002: 实时进度推送 测试步骤:**

| 步骤 | 操作 | WebSocket 消息 | UI 更新 |
|------|------|----------------|----------|
| 1 | 开始处理 | - | 显示进度条 0% |
| 2 | 等待音频提取 | `task_progress` (stage: extracting_audio) | 阶段:「提取音频」, ~5-10% |
| 3 | 等待语音识别 | `task_progress` (stage: recognizing_speech) | 阶段:「语音识别」, ~10-60% |
| 4 | 如有翻译 | `task_progress` (stage: translating) | 阶段:「翻译中」, ~60-70% |
| 5 | 导出阶段 | `task_progress` (stage: exporting) | 阶段:「导出字幕」, ~70-85% |
| 6 | 如有嵌入 | `task_progress` (stage: embedding) | 阶段:「嵌入字幕」, ~85-95% |
| 7 | 完成 | `task_status` (status: completed) | 进度 100%, 显示结果 |

**进度数据结构:**
```json
{
  "type": "task_progress",
  "task_id": "uuid",
  "data": {
    "status": "processing",
    "progress": {
      "stage": "recognizing_speech",
      "stage_name": "语音识别",
      "progress": 35.5,
      "message": "正在识别第 10 段...",
      "logs": ["日志1", "日志2"],
      "total_files": 3,
      "processed_files": 1
    },
    "duration": 125.5
  }
}
```

**检查点:**
- [ ] WebSocket 连接成功建立
- [ ] 各阶段进度正确推送
- [ ] 进度百分比平滑更新
- [ ] 阶段名称正确显示
- [ ] 完成时状态正确变更

---

### TC-WS-005: 连接断开与重连

**测试场景:**

| 场景 | 操作 | 预期行为 |
|------|------|----------|
| 页面刷新 | F5 刷新 | 连接断开，重新加载时重连 |
| 网络中断 | (模拟) 断开网络 | 连接关闭，显示离线状态 |
| 网络恢复 | (模拟) 恢复网络 | 尝试重连 (如实现) |
| 服务器重启 | 重启服务端 | 连接关闭，页面显示错误 |

**当前实现分析 (`web/static/js/app.js:180-186`):**
```javascript
this.ws.onclose = () => {
    console.log('WebSocket disconnected');
    // 注意: 当前版本没有自动重连逻辑
};
```

**建议的重连机制 (待实现):**
```javascript
// 建议增强: 指数退避重连
connectWebSocket() {
    const ws = new WebSocket(wsUrl);
    
    ws.onclose = () => {
        if (!this.manualClose && this.reconnectAttempts < 5) {
            setTimeout(() => {
                this.reconnectAttempts++;
                this.connectWebSocket();
            }, 1000 * Math.pow(2, this.reconnectAttempts));
        }
    };
}
```

**检查点:**
- [ ] 连接断开时正确检测
- [ ] 页面刷新后重新获取任务状态
- [ ] 服务器重启后任务状态可恢复
- [ ] 无内存泄漏

---

### TC-LOG-001: 日志输出完整性

**日志记录位置 (`web/tasks.py`):**
```python
class ProcessingTask:
    def add_log(self, message: str, level: str = "INFO"):
        timestamp = datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "level": level,
            "message": message
        }
        self.progress.logs.append(log_entry)
        self.progress.recent_logs = self.progress.logs[-10:]  # 最近10条
```

**日志级别:**
- `INFO` - 一般信息
- `WARNING` - 警告
- `ERROR` - 错误

**测试步骤:**

| 步骤 | 操作 | 日志检查点 |
|------|------|------------|
| 1 | 开始处理 | 「开始处理文件: xxx」 |
| 2 | 音频提取 | 「提取音频: xxx」 |
| 3 | 模型加载 | 「加载 Whisper 模型: base」 |
| 4 | 语音识别 | 「开始语音识别 (语言: zh)」 |
| 5 | 语言检测 | 「检测到语言: zh」 |
| 6 | 双语翻译 | 「开始生成双语字幕...」 |
| 7 | 导出 | 「导出 SRT: /path/to/file.srt」 |
| 8 | 嵌入 | 「嵌入字幕到视频...」 |
| 9 | 完成 | 「处理流程完成」 |

**日志 UI 显示 (`web/static/js/app.js:232-249`):**
```javascript
if (progress.logs && progress.logs.length > 0) {
    const lastLog = progress.logs[progress.logs.length - 1];
    // 添加到日志容器
    const p = document.createElement('p');
    p.textContent = lastLog;
    logContainer.appendChild(p);
    logContainer.scrollTop = logContainer.scrollHeight;  // 自动滚动
}
```

**检查点:**
- [ ] 所有关键阶段都有日志记录
- [ ] 日志实时显示在 UI 中
- [ ] 日志面板自动滚动到底部
- [ ] 错误日志级别正确区分

---

## 8. 测试接口稳定性

### 8.1 测试用例总览

| 测试ID | 测试项 | 优先级 | 测试类型 |
|--------|--------|--------|----------|
| TC-API-001 | REST API 基本调用 | 高 | 功能测试 |
| TC-API-002 | 并发请求处理 | 中 | 性能测试 |
| TC-API-003 | 任务取消功能 | 高 | 功能测试 |
| TC-API-004 | 任务删除功能 | 中 | 功能测试 |
| TC-API-005 | 无效参数处理 | 高 | 异常测试 |
| TC-API-006 | 不存在的任务访问 | 高 | 异常测试 |
| TC-CRASH-001 | 异常输入崩溃测试 | 高 | 稳定性测试 |
| TC-CRASH-002 | 内存泄漏检查 | 中 | 性能测试 |
| TC-CRASH-003 | 长时间运行稳定性 | 中 | 稳定性测试 |
| TC-UI-001 | 前端错误提示 | 高 | UI 测试 |
| TC-UI-002 | 加载状态处理 | 中 | UI 测试 |

---

### TC-API-001: REST API 完整测试

**API 列表 (`web/server.py`):**

| 方法 | 路径 | 功能 |
|------|------|------|
| GET | `/api/config` | 获取配置 |
| POST | `/api/upload` | 单文件上传 |
| POST | `/api/upload/batch` | 批量上传 |
| POST | `/api/process/{task_id}` | 启动处理 |
| GET | `/api/tasks` | 获取任务列表 |
| GET | `/api/tasks/{task_id}` | 获取任务详情 |
| POST | `/api/tasks/{task_id}/cancel` | 取消任务 |
| DELETE | `/api/tasks/{task_id}` | 删除任务 |
| GET | `/api/download/{task_id}/{format}` | 下载文件 |
| POST | `/api/editor/{task_id}/save` | 保存编辑 |

**API 测试脚本示例 (使用 httpx):**

```python
import httpx
import json

BASE_URL = "http://localhost:8000"

def test_api_config():
    """测试配置接口"""
    response = httpx.get(f"{BASE_URL}/api/config")
    assert response.status_code == 200
    data = response.json()
    assert "models" in data
    assert "languages" in data
    assert "max_file_size" in data
    print("✓ /api/config 测试通过")
    return data

def test_file_upload():
    """测试文件上传"""
    files = {"file": ("test.mp4", b"fake video content", "video/mp4")}
    response = httpx.post(f"{BASE_URL}/api/upload", files=files)
    # 注意: 假文件可能被拒绝，需要真实测试文件
    print(f"上传响应: {response.status_code}")
    return response.json() if response.status_code == 200 else None

def test_task_crud():
    """测试任务 CRUD"""
    # 1. 获取任务列表
    response = httpx.get(f"{BASE_URL}/api/tasks")
    assert response.status_code == 200
    tasks = response.json()
    print(f"任务数量: {tasks['total']}")
    
    if tasks['total'] > 0:
        task_id = tasks['tasks'][0]['task_id']
        
        # 2. 获取单个任务
        response = httpx.get(f"{BASE_URL}/api/tasks/{task_id}")
        assert response.status_code == 200
        
        # 3. 如果任务正在运行，测试取消
        # if tasks['tasks'][0]['status'] == 'processing':
        #     response = httpx.post(f"{BASE_URL}/api/tasks/{task_id}/cancel")
        #     assert response.status_code == 200

def test_invalid_task():
    """测试不存在的任务"""
    invalid_id = "00000000-0000-0000-0000-000000000000"
    
    # GET 不存在的任务
    response = httpx.get(f"{BASE_URL}/api/tasks/{invalid_id}")
    assert response.status_code == 404
    print("✓ 404 测试通过")
    
    # 取消不存在的任务
    response = httpx.post(f"{BASE_URL}/api/tasks/{invalid_id}/cancel")
    assert response.status_code == 404

if __name__ == "__main__":
    test_api_config()
    test_task_crud()
    test_invalid_task()
    print("\n所有 API 测试完成!")
```

**使用 Swagger UI 测试:**
1. 访问 `http://localhost:8000/docs`
2. 点击「Try it out」
3. 填写参数，点击「Execute」
4. 查看响应结果

**检查点:**
- [ ] 所有 API 端点响应正确
- [ ] 成功返回 200/201
- [ ] 不存在资源返回 404
- [ ] 无效参数返回 400
- [ ] 服务器错误返回 500 (应尽量避免)

---

### TC-API-003: 任务取消功能

**测试目标:** 验证正在运行的任务可以被正确取消

**测试步骤:**

| 步骤 | 操作 | 预期结果 |
|------|------|----------|
| 1 | 上传视频并开始处理 | 任务进入 processing 状态 |
| 2 | 快速点击「取消」按钮 | 取消请求发送 |
| 3 | 检查任务状态 | 变为 cancelled |
| 4 | 检查日志 | 显示「任务被取消，停止处理」 |
| 5 | 检查资源清理 | 临时文件正确处理 |

**关键代码 (`web/tasks.py`):**
```python
class ProcessingTask:
    @property
    def is_cancelled(self) -> bool:
        return self.status == TaskStatus.CANCELLED
    
    def cancel(self):
        if self.is_running:
            self.status = TaskStatus.CANCELLED
            self.add_log("任务被用户取消", "WARNING")
```

**处理器中的取消检查 (`web/processor.py:400-403`):**
```python
for i, input_file in enumerate(input_files):
    if task.is_cancelled:
        task.add_log("任务被取消，停止处理", "INFO")
        break
    # 继续处理...
```

**检查点:**
- [ ] 取消按钮在处理中可用
- [ ] 取消后任务状态正确更新
- [ ] 处理循环正确检测取消标志
- [ ] 取消后可重新处理

---

### TC-API-005: 无效参数处理

**测试矩阵:**

| 接口 | 无效参数 | 预期响应 |
|------|----------|----------|
| `POST /api/process/{task_id}` | 不存在的 task_id | 404 Not Found |
| `POST /api/process/{task_id}` | 无效的 model 名称 | 422 Validation Error |
| `POST /api/process/{task_id}` | 任务已在运行 | 400 Bad Request |
| `GET /api/download/{task_id}/{format}` | 无效的 format | 404 Not Found |
| `GET /api/download/{task_id}/{format}` | 任务未完成 | 400 Bad Request |
| `POST /api/upload` | 超过大小限制 | 400 Bad Request |
| `POST /api/upload` | 不支持的格式 | 400 Bad Request |

**关键代码 - 参数验证 (`web/server.py:261-268`):**
```python
@app.post("/api/process/{task_id}")
async def start_processing(task_id: str, options: ProcessOptions):
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"任务不存在: {task_id}")
    
    if task.is_running:
        raise HTTPException(status_code=400, detail="任务正在运行中")
```

---

### TC-UI-001: 前端错误提示

**测试目标:** 验证前端对各种错误情况的友好提示

**测试场景:**

| 场景 | 操作 | 预期 UI 行为 |
|------|------|--------------|
| 网络错误 | 服务器未启动时点击上传 | 显示「网络连接失败，请稍后重试」 |
| 上传失败 | 上传超大文件 | 显示红色通知:「文件过大，最大允许 500MB」 |
| 处理失败 | 处理过程中出错 | 显示错误通知，任务状态标红 |
| 表单验证 | 未选择文件点击「开始处理」 | 提示「请先选择文件」 |
| 编辑保存失败 | 保存时网络中断 | 显示错误，保留编辑内容 |

**关键代码 - 通知系统 (`web/static/js/app.js:595-633`):**
```javascript
showNotification(message, type = 'info') {
    // type: info / success / error / warning
    const icons = {
        'info': 'ri-information-line',
        'success': 'ri-checkbox-circle-line',
        'error': 'ri-error-warning-line',
        'warning': 'ri-alert-line'
    };
    // 显示 3 秒后自动消失
}
```

**检查点:**
- [ ] 所有错误情况都有友好提示
- [ ] 错误信息不包含技术堆栈
- [ ] 通知位置明显 (通常右上角)
- [ ] 不同类型使用不同颜色/图标

---

### TC-UI-002: 加载状态处理

**测试目标:** 验证各种加载和等待状态的正确显示

**测试场景:**

| 场景 | 操作 | 预期 UI 行为 |
|------|------|--------------|
| 文件上传中 | 点击「开始处理」后 | 按钮显示「上传中...」+ 加载动画 |
| 处理中 | 语音识别阶段 | 进度条更新，阶段名称显示 |
| 取消中 | 点击「取消」后 | 按钮禁用，显示「取消中...」 |
| 保存中 | 编辑器点击「保存」 | 按钮显示加载状态 |
| 导出中 | 点击「导出」 | 模态框显示进度 |

**关键代码 - 按钮状态 (`web/static/js/app.js:98-130`):**
```javascript
async startProcessing() {
    startButton.disabled = true;
    startButton.classList.add('button-loading');
    startButton.textContent = '上传中...';
    // ... 处理完成后恢复
}
```

**检查点:**
- [ ] 所有异步操作都有加载指示
- [ ] 加载期间防止重复点击
- [ ] 操作完成/失败后正确恢复状态
- [ ] 进度条平滑动画

---

## 9. 测试结果记录模板

### 9.1 测试执行摘要

| 项目 | 内容 |
|------|------|
| 测试日期 | YYYY-MM-DD |
| 测试人员 | xxx |
| 环境 | Windows / Python 3.10 / FastAPI |
| 服务器状态 | 本地: http://localhost:8000 |
| 测试文件位置 | `test_files/` |

---

### 9.2 模块 1: 文件上传测试结果

| 测试ID | 测试项 | 结果 | 备注/失败原因 |
|--------|--------|------|---------------|
| TC-UPLOAD-001 | 有效 MP4 上传 | ☐ 通过 / ☐ 失败 | |
| TC-UPLOAD-002 | 有效 MP3 上传 | ☐ 通过 / ☐ 失败 | |
| TC-UPLOAD-003 | 有效 WAV 上传 | ☐ 通过 / ☐ 失败 | |
| TC-UPLOAD-004 | 有效 MOV 上传 | ☐ 通过 / ☐ 失败 | |
| TC-UPLOAD-005 | 空文件上传 | ☐ 通过 / ☐ 失败 | |
| TC-UPLOAD-006 | 超大文件上传 | ☐ 通过 / ☐ 失败 | |
| TC-UPLOAD-007 | 无效格式上传 | ☐ 通过 / ☐ 失败 | |
| TC-UPLOAD-008 | 损坏文件上传 | ☐ 通过 / ☐ 失败 | |
| TC-UPLOAD-009 | 拖拽上传 | ☐ 通过 / ☐ 失败 | |
| TC-UPLOAD-010 | 连续多次上传 | ☐ 通过 / ☐ 失败 | |

**模块 1 统计:**
- 通过: ___ / 10
- 失败: ___ / 10
- 阻塞问题: ___

---

### 9.3 模块 2: 字幕生成测试结果

| 测试ID | 测试项 | 结果 | 备注/失败原因 |
|--------|--------|------|---------------|
| TC-GEN-001 | 单语中文生成 | ☐ 通过 / ☐ 失败 | |
| TC-GEN-002 | 单语英文生成 | ☐ 通过 / ☐ 失败 | |
| TC-GEN-003 | 自动语言检测 | ☐ 通过 / ☐ 失败 | |
| TC-GEN-004 | 双语字幕生成 | ☐ 通过 / ☐ 失败 | |
| TC-GEN-005 | 不同模型对比 | ☐ 通过 / ☐ 失败 | |
| TC-GEN-006 | 断句准确性 | ☐ 通过 / ☐ 失败 | |
| TC-GEN-007 | 时间轴准确性 | ☐ 通过 / ☐ 失败 | |
| TC-GEN-008 | 静音片段处理 | ☐ 通过 / ☐ 失败 | |
| TC-GEN-009 | 长音频处理 | ☐ 通过 / ☐ 失败 | |
| TC-GEN-010 | 进度显示完整 | ☐ 通过 / ☐ 失败 | |

**模块 2 统计:**
- 通过: ___ / 10
- 失败: ___ / 10

---

### 9.4 模块 3: 字幕编辑测试结果

| 测试ID | 测试项 | 结果 | 备注/失败原因 |
|--------|--------|------|---------------|
| TC-EDIT-001 | 文本修改 | ☐ 通过 / ☐ 失败 | |
| TC-EDIT-002 | 时间轴调整 | ☐ 通过 / ☐ 失败 | |
| TC-EDIT-003 | 字幕合并 | ☐ 通过 / ☐ 失败 | |
| TC-EDIT-004 | 字幕拆分 | ☐ 通过 / ☐ 失败 | |
| TC-EDIT-005 | 字幕删除 | ☐ 通过 / ☐ 失败 | |
| TC-EDIT-006 | 撤销/重做 | ☐ 通过 / ☐ 失败 | |
| TC-EDIT-007 | 时间批量移位 | ☐ 通过 / ☐ 失败 | |
| TC-EDIT-008 | 实时样式预览 | ☐ 通过 / ☐ 失败 | |
| TC-EDIT-009 | 字幕搜索 | ☐ 通过 / ☐ 失败 | |
| TC-EDIT-010 | 保存与重载 | ☐ 通过 / ☐ 失败 | |

**模块 3 统计:**
- 通过: ___ / 10
- 失败: ___ / 10

---

### 9.5 模块 4: 导出下载测试结果

| 测试ID | 测试项 | 结果 | 备注/失败原因 |
|--------|--------|------|---------------|
| TC-EXPORT-001 | SRT 格式导出 | ☐ 通过 / ☐ 失败 | |
| TC-EXPORT-002 | ASS 格式导出 | ☐ 通过 / ☐ 失败 | |
| TC-EXPORT-003 | VTT 格式导出 | ☐ 通过 / ☐ 失败 | |
| TC-EXPORT-004 | 自定义字体样式 | ☐ 通过 / ☐ 失败 | |
| TC-EXPORT-005 | 字体颜色设置 | ☐ 通过 / ☐ 失败 | |
| TC-EXPORT-006 | 字幕位置设置 | ☐ 通过 / ☐ 失败 | |
| TC-EXPORT-007 | 描边样式设置 | ☐ 通过 / ☐ 失败 | |
| TC-EXPORT-008 | 多格式同时导出 | ☐ 通过 / ☐ 失败 | |
| TC-EXPORT-009 | 编辑后重新导出 | ☐ 通过 / ☐ 失败 | |
| TC-EXPORT-010 | 下载文件名 | ☐ 通过 / ☐ 失败 | |

**模块 4 统计:**
- 通过: ___ / 10
- 失败: ___ / 10

---

### 9.6 模块 5: 字幕硬嵌入测试结果

| 测试ID | 测试项 | 结果 | 备注/失败原因 |
|--------|--------|------|---------------|
| TC-EMBED-001 | 基本字幕嵌入 | ☐ 通过 / ☐ 失败 | |
| TC-EMBED-002 | 双语字幕嵌入 | ☐ 通过 / ☐ 失败 | |
| TC-EMBED-003 | 自定义样式嵌入 | ☐ 通过 / ☐ 失败 | |
| TC-EMBED-004 | GPU 加速嵌入 | ☐ 通过 / ☐ 失败 | |
| TC-EMBED-005 | 不同质量预设 | ☐ 通过 / ☐ 失败 | |
| TC-EMBED-006 | 长视频嵌入 | ☐ 通过 / ☐ 失败 | |
| TC-EMBED-007 | 输出视频验证 | ☐ 通过 / ☐ 失败 | |
| TC-EMBED-008 | FFmpeg 错误处理 | ☐ 通过 / ☐ 失败 | |

**模块 5 统计:**
- 通过: ___ / 8
- 失败: ___ / 8

---

### 9.7 模块 6: 批量处理与 WebSocket 测试结果

| 测试ID | 测试项 | 结果 | 备注/失败原因 |
|--------|--------|------|---------------|
| TC-BATCH-001 | 多文件批量上传 | ☐ 通过 / ☐ 失败 | |
| TC-BATCH-002 | 批量进度显示 | ☐ 通过 / ☐ 失败 | |
| TC-BATCH-003 | 批量结果统计 | ☐ 通过 / ☐ 失败 | |
| TC-WS-001 | WebSocket 连接 | ☐ 通过 / ☐ 失败 | |
| TC-WS-002 | 实时进度推送 | ☐ 通过 / ☐ 失败 | |
| TC-WS-003 | 状态变更通知 | ☐ 通过 / ☐ 失败 | |
| TC-WS-004 | 日志实时推送 | ☐ 通过 / ☐ 失败 | |
| TC-WS-005 | 断开与重连 | ☐ 通过 / ☐ 失败 | |
| TC-WS-006 | 多任务广播 | ☐ 通过 / ☐ 失败 | |
| TC-LOG-001 | 日志输出完整 | ☐ 通过 / ☐ 失败 | |
| TC-LOG-002 | 日志级别区分 | ☐ 通过 / ☐ 失败 | |

**模块 6 统计:**
- 通过: ___ / 11
- 失败: ___ / 11

---

### 9.8 模块 7: 接口稳定性测试结果

| 测试ID | 测试项 | 结果 | 备注/失败原因 |
|--------|--------|------|---------------|
| TC-API-001 | REST API 基本调用 | ☐ 通过 / ☐ 失败 | |
| TC-API-002 | 并发请求处理 | ☐ 通过 / ☐ 失败 | |
| TC-API-003 | 任务取消功能 | ☐ 通过 / ☐ 失败 | |
| TC-API-004 | 任务删除功能 | ☐ 通过 / ☐ 失败 | |
| TC-API-005 | 无效参数处理 | ☐ 通过 / ☐ 失败 | |
| TC-API-006 | 不存在任务访问 | ☐ 通过 / ☐ 失败 | |
| TC-CRASH-001 | 异常输入崩溃 | ☐ 通过 / ☐ 失败 | |
| TC-CRASH-002 | 内存泄漏检查 | ☐ 通过 / ☐ 失败 | |
| TC-CRASH-003 | 长时间运行稳定 | ☐ 通过 / ☐ 失败 | |
| TC-UI-001 | 前端错误提示 | ☐ 通过 / ☐ 失败 | |
| TC-UI-002 | 加载状态处理 | ☐ 通过 / ☐ 失败 | |

**模块 7 统计:**
- 通过: ___ / 11
- 失败: ___ / 11

---

### 9.9 总体测试统计

| 模块 | 用例数 | 通过 | 失败 | 通过率 |
|------|--------|------|------|--------|
| 1. 文件上传 | 10 | | | ___% |
| 2. 字幕生成 | 10 | | | ___% |
| 3. 字幕编辑 | 10 | | | ___% |
| 4. 导出下载 | 10 | | | ___% |
| 5. 字幕硬嵌入 | 8 | | | ___% |
| 6. 批量/WebSocket | 11 | | | ___% |
| 7. 接口稳定性 | 11 | | | ___% |
| **总计** | **70** | | | ___% |

---

### 9.10 失败项详细记录

#### 失败项 1:
- **测试ID:** TC-XXXX-XXX
- **测试项:** xxx
- **失败现象:** xxx
- **错误信息/日志:** 
```
粘贴错误日志或截图描述
```
- **可能原因分析:** 
  1. xxx
  2. xxx
- **建议修复方案:** 
  - 方案1: xxx
  - 方案2: xxx

---

#### 失败项 2:
- **测试ID:** TC-XXXX-XXX
- **测试项:** xxx
- **失败现象:** xxx
- **错误信息/日志:** 
```
粘贴错误日志
```
- **可能原因分析:** xxx
- **建议修复方案:** xxx

---

### 9.11 测试结论与建议

#### 总体评价:
☐ 可发布 / ☐ 需修复后发布 / ☐ 阻塞问题较多

#### 阻塞问题 (必须修复):
1. xxx
2. xxx

#### 重要问题 (建议修复):
1. xxx
2. xxx

#### 优化建议 (非紧急):
1. xxx
2. xxx

#### 测试环境建议:
1. 建议增加自动化测试脚本
2. 建议准备标准测试音视频素材库
3. 建议建立 CI/CD 流水线

---

## 附录

### A. 快速测试命令

```bash
# 1. 启动服务器
python run_web.py

# 2. 运行现有模块测试
python test_web_features.py

# 3. 运行核心模块测试
python test_modules.py

# 4. API 健康检查
curl http://localhost:8000/api/config

# 5. 查看 Swagger 文档
# 浏览器打开: http://localhost:8000/docs
```

### B. 关键代码位置速查

| 功能模块 | 文件路径 | 关键行 |
|----------|----------|--------|
| 上传接口 | `web/server.py:138-187` | `/api/upload` |
| 处理逻辑 | `web/processor.py:253-355` | `_process_file_sync` |
| WebSocket | `web/websocket_manager.py` | 全部 |
| 字幕导出 | `subtitle_exporter.py` | 全部 |
| 字幕嵌入 | `subtitle_embedder.py` | 全部 |
| 前端主页 | `web/static/js/app.js` | 全部 |
| 前端编辑器 | `web/static/js/editor.js` | 全部 |

### C. 测试文件准备脚本 (PowerShell)

```powershell
# 创建测试目录
New-Item -ItemType Directory -Force -Path "test_files"

# 创建空文件
New-Item -ItemType File -Force -Path "test_files\test_empty.mp4"

# 创建无效文本文件
Set-Content -Path "test_files\test_invalid.txt" -Value "This is not a valid video file"

# 使用 FFmpeg 创建测试视频 (如已安装)
# ffmpeg -f lavfi -i testsrc=duration=10:size=1280x720:rate=30 -c:v libx264 test_files\test_valid.mp4

Write-Host "测试文件已准备完成" -ForegroundColor Green
```

---

**文档版本:** v1.0  
**最后更新:** 2026-05-02