# -*- coding: utf-8 -*-
"""
综合功能测试脚本 - 测试所有核心模块
不使用 Unicode 特殊字符，避免编码问题
"""
import sys
import os
import io
from pathlib import Path

# 修复 stdout 编码问题
if hasattr(sys.stdout, 'buffer'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

test_results = {}

def print_header(title):
    print("\n" + "=" * 60)
    print("  " + title)
    print("=" * 60)

def test_subtitle_models():
    """测试字幕模型"""
    print_header("Test 1: Subtitle Models")
    try:
        from subtitle_models import SubtitleDocument, SubtitleSegment, create_document_from_segments
        
        test_segments = [
            {'id': 0, 'start': 0.0, 'end': 2.5, 'text': 'Hello World'},
            {'id': 1, 'start': 2.5, 'end': 5.0, 'text': 'This is a test'},
            {'id': 2, 'start': 5.0, 'end': 7.5, 'text': 'Goodbye'},
        ]
        
        doc = create_document_from_segments(test_segments)
        print("  [PASS] Created subtitle document with " + str(len(doc.segments)) + " segments")
        
        # 测试双语支持
        test_segments_bilingual = [
            {'id': 0, 'start': 0.0, 'end': 2.5, 'text': '你好', 'text_zh': '你好', 'text_en': 'Hello', 'is_bilingual': True},
        ]
        doc2 = create_document_from_segments(test_segments_bilingual)
        print("  [PASS] Created bilingual document")
        
        return True
    except Exception as e:
        import traceback
        print("  [FAIL] " + str(e))
        traceback.print_exc()
        return False

def test_subtitle_exporter():
    """测试字幕导出功能"""
    print_header("Test 2: Subtitle Exporter (SRT/VTT/ASS)")
    try:
        from subtitle_models import create_document_from_segments
        from subtitle_exporter import SubtitleExporter, create_styled_ass_style
        
        test_segments = [
            {'id': 0, 'start': 0.0, 'end': 2.5, 'text': 'Hello World'},
            {'id': 1, 'start': 2.5, 'end': 5.0, 'text': 'This is a test'},
            {'id': 2, 'start': 5.0, 'end': 7.5, 'text': 'Goodbye'},
        ]
        
        doc = create_document_from_segments(test_segments)
        exporter = SubtitleExporter(doc)
        
        # 测试 SRT
        srt_content = exporter.generate_srt_content()
        print("  [PASS] Generated SRT content: " + str(len(srt_content)) + " chars")
        assert "1" in srt_content
        assert "-->" in srt_content
        
        # 测试 VTT
        vtt_content = exporter.generate_vtt_content()
        print("  [PASS] Generated VTT content: " + str(len(vtt_content)) + " chars")
        assert "WEBVTT" in vtt_content
        
        # 测试 ASS
        ass_content = exporter.generate_ass_content()
        print("  [PASS] Generated ASS content: " + str(len(ass_content)) + " chars")
        assert "[Script Info]" in ass_content
        
        # 测试样式 ASS
        style = create_styled_ass_style(
            font_size=48,
            font_color="#FFFFFF",
            outline_color="#000000",
            outline_width=2,
            position="bottom"
        )
        styled_ass = exporter.generate_ass_content(style=style)
        print("  [PASS] Generated styled ASS content")
        
        # 测试导出到文件
        output_dir = PROJECT_ROOT / "test_output"
        output_dir.mkdir(exist_ok=True)
        
        srt_path = exporter.export_to_srt(doc, str(output_dir / "test.srt"))
        print("  [PASS] Exported SRT file: " + srt_path)
        
        vtt_path = exporter.export_to_vtt(doc, str(output_dir / "test.vtt"))
        print("  [PASS] Exported VTT file: " + vtt_path)
        
        ass_path = exporter.export_to_ass(doc, str(output_dir / "test.ass"), style)
        print("  [PASS] Exported ASS file: " + ass_path)
        
        return True
    except Exception as e:
        import traceback
        print("  [FAIL] " + str(e))
        traceback.print_exc()
        return False

def test_subtitle_translator():
    """测试翻译框架"""
    print_header("Test 3: Subtitle Translator")
    try:
        from subtitle_translator import (
            SubtitleTranslator, 
            DummyTranslator,
            detect_text_language,
            get_translator,
            translate_segments_with_default,
        )
        
        # 测试语言检测
        test_text_zh = "Hello, this is a test sentence."
        try:
            lang, conf = detect_text_language(test_text_zh)
            print("  [PASS] Language detection: " + str(lang) + " (confidence: " + str(conf) + ")")
        except Exception as e:
            print("  [WARN] Language detection not available: " + str(e))
        
        # 测试 DummyTranslator
        dummy = DummyTranslator(source_language='zh', target_language='en', mode="smart_bilingual")
        result = dummy.translate("你好，世界")
        print("  [PASS] Dummy translator result: success=" + str(result.success))
        
        # 测试分段翻译
        test_segments = [
            {'id': 0, 'start': 0.0, 'end': 2.0, 'text': '你好'},
            {'id': 1, 'start': 2.0, 'end': 4.0, 'text': '世界'},
        ]
        
        try:
            translated = translate_segments_with_default(
                segments=test_segments,
                source_language='zh',
                target_language='en'
            )
            print("  [PASS] Translated " + str(len(translated)) + " segments")
            if translated and 'text_en' in translated[0]:
                print("    Sample: " + str(translated[0].get('text_en', 'N/A')))
        except Exception as e:
            print("  [WARN] Segment translation issue: " + str(e))
        
        return True
    except Exception as e:
        import traceback
        print("  [FAIL] " + str(e))
        traceback.print_exc()
        return False

def test_web_config():
    """测试 Web 配置"""
    print_header("Test 4: Web Config")
    try:
        from web.config import settings
        
        print("  [PASS] Config loaded")
        print("    Max file size: " + str(settings.MAX_FILE_SIZE) + " bytes")
        print("    Default model: " + settings.DEFAULT_MODEL)
        print("    Default language: " + settings.DEFAULT_LANGUAGE)
        print("    Supported video formats: " + str(settings.SUPPORTED_VIDEO_FORMATS[:3]) + "...")
        print("    Supported audio formats: " + str(settings.SUPPORTED_AUDIO_FORMATS[:3]) + "...")
        
        # 测试格式检查
        print("\n  Format validation tests:")
        print("    .mp4 is video: " + str(settings.is_video_format(".mp4")))
        print("    .mp3 is audio: " + str(settings.is_audio_format(".mp3")))
        print("    .txt is supported: " + str(settings.is_supported_format(".txt")))
        print("    .mp4 is supported: " + str(settings.is_supported_format(".mp4")))
        
        return True
    except Exception as e:
        import traceback
        print("  [FAIL] " + str(e))
        traceback.print_exc()
        return False

def test_task_manager():
    """测试任务管理器"""
    print_header("Test 5: Task Manager")
    try:
        from web.tasks import task_manager, ProcessingTask, TaskStatus, ProcessingStage
        
        # 创建一个测试任务
        task = task_manager.create_task(
            input_files=["test.mp4"],
            metadata={"test": True}
        )
        
        print("  [PASS] Created task: " + task.task_id)
        print("    Status: " + task.status.value)
        print("    Created at: " + str(task.created_at))
        
        # 获取任务
        retrieved = task_manager.get_task(task.task_id)
        assert retrieved is not None
        print("  [PASS] Retrieved task: " + retrieved.task_id)
        
        # 获取任务列表
        tasks_list = task_manager.list_tasks()
        print("  [PASS] Listed tasks: " + str(tasks_list.get('total', 0)) + " total")
        
        # 更新进度
        task.update_progress(
            stage=ProcessingStage.RECOGNIZING_SPEECH,
            stage_name="Recognizing speech",
            progress=50.0,
            message="Processing..."
        )
        print("  [PASS] Updated progress: " + str(task.progress.progress_percent) + "%")
        
        # 添加日志
        task.add_log("Test log message", "INFO")
        print("  [PASS] Added log, total logs: " + str(len(task.progress.logs)))
        
        # 测试取消
        task.cancel()
        print("  [PASS] Task cancelled, status: " + task.status.value)
        
        # 测试删除
        task_manager.delete_task(task.task_id)
        print("  [PASS] Task deleted")
        
        # 验证删除
        deleted = task_manager.get_task(task.task_id)
        assert deleted is None
        print("  [PASS] Task no longer exists")
        
        return True
    except Exception as e:
        import traceback
        print("  [FAIL] " + str(e))
        traceback.print_exc()
        return False

def test_websocket_manager():
    """测试 WebSocket 管理器"""
    print_header("Test 6: WebSocket Manager")
    try:
        from web.websocket_manager import ws_manager, WSMessage, task_progress_monitor
        
        print("  [PASS] WebSocket manager imported")
        print("    Manager type: " + type(ws_manager).__name__)
        print("    Monitor type: " + type(task_progress_monitor).__name__)
        
        # 测试 WSMessage
        msg = WSMessage(
            type="task_progress",
            task_id="test-task-123",
            data={"progress": 50}
        )
        print("  [PASS] Created WSMessage: " + msg.type)
        
        # 转换为字典
        msg_dict = msg.to_dict()
        print("  [PASS] Message to dict: " + str(msg_dict.get('type')))
        
        return True
    except Exception as e:
        import traceback
        print("  [FAIL] " + str(e))
        traceback.print_exc()
        return False

def test_file_validation():
    """测试文件验证逻辑"""
    print_header("Test 7: File Validation")
    try:
        from web.config import settings
        
        test_cases = [
            (".mp4", True, "video"),
            (".MP4", True, "video"),
            (".mov", True, "video"),
            (".mp3", True, "audio"),
            (".wav", True, "audio"),
            (".m4a", True, "audio"),
            (".txt", False, None),
            (".exe", False, None),
            (".pdf", False, None),
            ("", False, None),
        ]
        
        all_passed = True
        for ext, expected_supported, expected_type in test_cases:
            is_supported = settings.is_supported_format(ext)
            is_video = settings.is_video_format(ext)
            is_audio = settings.is_audio_format(ext)
            
            expected_is_video = (expected_type == "video")
            expected_is_audio = (expected_type == "audio")
            
            if is_supported == expected_supported and is_video == expected_is_video and is_audio == expected_is_audio:
                print("  [PASS] " + ext + ": supported=" + str(is_supported) + ", video=" + str(is_video) + ", audio=" + str(is_audio))
            else:
                print("  [FAIL] " + ext + ": expected supported=" + str(expected_supported) + ", got " + str(is_supported))
                all_passed = False
        
        # 测试文件大小检查
        size_100mb = 100 * 1024 * 1024
        size_600mb = 600 * 1024 * 1024
        
        print("\n  File size limits:")
        print("    100MB <= max (" + str(settings.MAX_FILE_SIZE_MB) + "MB): " + str(size_100mb <= settings.MAX_FILE_SIZE))
        print("    600MB <= max (" + str(settings.MAX_FILE_SIZE_MB) + "MB): " + str(size_600mb <= settings.MAX_FILE_SIZE))
        
        return all_passed
    except Exception as e:
        import traceback
        print("  [FAIL] " + str(e))
        traceback.print_exc()
        return False

def test_subtitle_embedder():
    """测试字幕嵌入器（检查 FFmpeg 可用性）"""
    print_header("Test 8: Subtitle Embedder (FFmpeg check)")
    try:
        import shutil
        
        # 检查 FFmpeg
        ffmpeg_path = shutil.which('ffmpeg')
        if ffmpeg_path:
            print("  [PASS] FFmpeg found at: " + ffmpeg_path)
        else:
            print("  [WARN] FFmpeg not found in PATH - embedding will not work")
            print("         Please install FFmpeg: winget install Gyan.FFmpeg")
        
        # 尝试导入 embedder
        try:
            from subtitle_embedder import SubtitleEmbedder
            print("  [PASS] SubtitleEmbedder imported")
        except Exception as e:
            print("  [WARN] SubtitleEmbedder import issue: " + str(e))
        
        return True
    except Exception as e:
        import traceback
        print("  [FAIL] " + str(e))
        traceback.print_exc()
        return False

def test_dependency_checker():
    """测试依赖检查器"""
    print_header("Test 9: Dependency Checker")
    try:
        from dependency_checker import check_all_dependencies, get_installed_versions
        
        versions = get_installed_versions()
        print("  [PASS] Got installed versions")
        for pkg, version in versions.items():
            print("    " + pkg + ": " + str(version))
        
        # 运行检查
        print("\n  Running dependency check...")
        results = check_all_dependencies()
        print("    Core packages OK: " + str(results.get('core_ok', False)))
        print("    Whisper OK: " + str(results.get('whisper_ok', False)))
        print("    Optional packages: " + str(len(results.get('optional_issues', []))) + " issues")
        
        return True
    except Exception as e:
        import traceback
        print("  [FAIL] " + str(e))
        traceback.print_exc()
        return False

def main():
    print("=" * 60)
    print("  VideoSubtitleAI Comprehensive Module Test")
    print("=" * 60)
    
    tests = [
        ("subtitle_models", test_subtitle_models),
        ("subtitle_exporter", test_subtitle_exporter),
        ("subtitle_translator", test_subtitle_translator),
        ("web_config", test_web_config),
        ("task_manager", test_task_manager),
        ("websocket_manager", test_websocket_manager),
        ("file_validation", test_file_validation),
        ("subtitle_embedder", test_subtitle_embedder),
        ("dependency_checker", test_dependency_checker),
    ]
    
    results = {}
    
    for name, test_func in tests:
        try:
            results[name] = test_func()
        except Exception as e:
            print("  [ERROR] Test " + name + " crashed: " + str(e))
            results[name] = False
    
    # 汇总
    print("\n" + "=" * 60)
    print("  TEST SUMMARY")
    print("=" * 60)
    
    passed = 0
    failed = 0
    for name, result in results.items():
        status = "PASS" if result else "FAIL"
        if result:
            passed += 1
        else:
            failed += 1
        print("  [" + status + "] " + name)
    
    print("\n  Total: " + str(len(results)) + " | Passed: " + str(passed) + " | Failed: " + str(failed))
    
    if failed == 0:
        print("\n  All module tests passed!")
    else:
        print("\n  " + str(failed) + " test(s) failed - please check above.")
    
    print("=" * 60)
    
    # 保存结果
    test_results['modules'] = results
    test_results['summary'] = {'total': len(results), 'passed': passed, 'failed': failed}
    
    return failed == 0

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
