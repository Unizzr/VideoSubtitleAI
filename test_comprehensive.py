# -*- coding: utf-8 -*-
"""
综合功能测试脚本 - 测试所有核心模块
修复后的版本：使用正确的 API
"""
import sys
import os
import io
import json
from pathlib import Path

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
        
        srt_content = exporter.generate_srt_content()
        print("  [PASS] Generated SRT content: " + str(len(srt_content)) + " chars")
        assert "1" in srt_content
        assert "-->" in srt_content
        
        vtt_content = exporter.generate_vtt_content()
        print("  [PASS] Generated VTT content: " + str(len(vtt_content)) + " chars")
        assert "WEBVTT" in vtt_content
        
        ass_content = exporter.generate_ass_content()
        print("  [PASS] Generated ASS content: " + str(len(ass_content)) + " chars")
        assert "[Script Info]" in ass_content
        
        # 使用正确的参数名: primary_color (不是 font_color), alignment (不是 position)
        # alignment: 2=底部, 5=居中, 8=顶部
        style = create_styled_ass_style(
            font_name="Microsoft YaHei",
            font_size=48,
            primary_color="#FFFFFF",  # 正确的参数名
            outline_color="#000000",
            outline_width=2,
            alignment=2,  # 2=底部对齐
        )
        print("  [PASS] Created styled ASS style")
        
        # 使用正确的参数名: default_style (不是 style)
        styled_ass = exporter.generate_ass_content(default_style=style)
        print("  [PASS] Generated styled ASS content")
        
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
        )
        
        test_text_en = "Hello, this is a test sentence."
        try:
            lang, conf = detect_text_language(test_text_en)
            print("  [PASS] Language detection: " + str(lang) + " (confidence: " + str(conf) + ")")
        except Exception as e:
            print("  [WARN] Language detection not available: " + str(e))
        
        dummy = DummyTranslator(source_language='zh', target_language='en', mode="smart_bilingual")
        result = dummy.translate("你好，世界")
        print("  [PASS] Dummy translator result: success=" + str(result.success))
        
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
        print("    UPLOAD_DIR: " + str(settings.UPLOAD_DIR))
        print("    OUTPUT_DIR: " + str(settings.OUTPUT_DIR))
        print("    MAX_FILE_SIZE: " + str(settings.MAX_FILE_SIZE) + " bytes")
        
        # 测试新添加的兼容别名属性
        print("    VIDEO_FORMATS (alias): " + str(settings.VIDEO_FORMATS[:3]) + "...")
        print("    AUDIO_FORMATS (alias): " + str(settings.AUDIO_FORMATS[:3]) + "...")
        print("    MAX_FILE_SIZE_MB (alias): " + str(settings.MAX_FILE_SIZE_MB) + " MB")
        
        print("\n  Format validation tests:")
        print("    .mp4 is video: " + str(settings.is_video_format(".mp4")))
        print("    .mp3 is audio: " + str(settings.is_audio_format(".mp3")))
        print("    .txt is supported: " + str(settings.is_supported_format(".txt")))
        print("    .mp4 is supported: " + str(settings.is_supported_format(".mp4")))
        
        # 验证新旧属性名相同
        assert settings.VIDEO_FORMATS == settings.SUPPORTED_VIDEO_FORMATS
        assert settings.AUDIO_FORMATS == settings.SUPPORTED_AUDIO_FORMATS
        print("\n  [PASS] Alias properties work correctly!")
        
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
        
        task = task_manager.create_task(
            input_files=["test.mp4"],
            metadata={"test": True}
        )
        
        print("  [PASS] Created task: " + task.task_id)
        print("    Status: " + task.status.value)
        print("    Created at: " + str(task.created_at))
        
        retrieved = task_manager.get_task(task.task_id)
        assert retrieved is not None
        print("  [PASS] Retrieved task: " + retrieved.task_id)
        
        # 使用正确的方法名: get_all_tasks() (不是 list_tasks())
        all_tasks = task_manager.get_all_tasks()
        print("  [PASS] Got all tasks: " + str(len(all_tasks)) + " total")
        
        # 使用正确的方法名: update_stage (不是 update_progress)
        task.update_stage(
            stage=ProcessingStage.RECOGNIZING_SPEECH,
            message="Processing...",
            progress=50.0
        )
        print("  [PASS] Updated progress: " + str(task.progress.progress) + "%")
        
        task.add_log("Test log message", "INFO")
        print("  [PASS] Added log, total logs: " + str(len(task.progress.logs)))
        
        task.cancel()
        print("  [PASS] Task cancelled, status: " + task.status.value)
        
        # 使用正确的方法名: remove_task() (不是 delete_task())
        task_manager.remove_task(task.task_id)
        print("  [PASS] Task removed")
        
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
        
        msg = WSMessage(
            type="task_progress",
            task_id="test-task-123",
            data={"progress": 50}
        )
        print("  [PASS] Created WSMessage: " + msg.type)
        
        # 使用正确的方法名: to_json() (不是 to_dict())
        json_str = msg.to_json()
        print("  [PASS] Message to_json: " + str(len(json_str)) + " chars")
        
        # 验证 JSON 格式
        parsed = json.loads(json_str)
        assert parsed.get("type") == "task_progress"
        assert parsed.get("task_id") == "test-task-123"
        print("  [PASS] JSON format is valid")
        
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
        
        print("\n  File size limits:")
        size_100mb = 100 * 1024 * 1024
        size_600mb = 600 * 1024 * 1024
        print("    100MB <= MAX_FILE_SIZE (" + str(settings.MAX_FILE_SIZE) + "): " + str(size_100mb <= settings.MAX_FILE_SIZE))
        print("    600MB <= MAX_FILE_SIZE (" + str(settings.MAX_FILE_SIZE) + "): " + str(size_600mb <= settings.MAX_FILE_SIZE))
        
        # 使用新的别名属性
        print("    MAX_FILE_SIZE_MB (alias): " + str(settings.MAX_FILE_SIZE_MB) + " MB")
        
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
        
        ffmpeg_path = shutil.which('ffmpeg')
        if ffmpeg_path:
            print("  [PASS] FFmpeg found at: " + ffmpeg_path)
        else:
            print("  [WARN] FFmpeg not found in PATH - embedding will not work")
            print("         Please install FFmpeg: winget install Gyan.FFmpeg")
        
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
        # 使用正确的函数名
        from dependency_checker import check_dependencies, print_dependency_report, DependencyChecker
        
        print("  [PASS] DependencyChecker imported")
        
        # 创建实例并检查
        checker = DependencyChecker()
        checker.check_all()
        
        print("  [PASS] Ran dependency check")
        print("    Python version OK: " + str(checker.python_version_ok))
        print("    All required OK: " + str(checker.is_all_ok()))
        
        # 使用便捷函数
        all_ok, checker2 = check_dependencies()
        print("  [PASS] check_dependencies() returned: all_ok=" + str(all_ok))
        
        return True
    except Exception as e:
        import traceback
        print("  [FAIL] " + str(e))
        traceback.print_exc()
        return False

def test_web_server_import():
    """测试 Web 服务器完整导入"""
    print_header("Test 10: Web Server Full Import")
    try:
        # 测试完整导入 server.py
        from web.server import app
        
        print("  [PASS] FastAPI app imported successfully")
        print("    App title: " + str(app.title))
        print("    Version: " + str(app.version))
        
        # 检查路由
        routes = []
        for route in app.routes:
            if hasattr(route, "path"):
                routes.append(route.path)
        
        print("  [PASS] Found " + str(len(routes)) + " routes")
        print("    Sample routes: " + str(routes[:5]) + "...")
        
        # 验证关键路由存在
        expected_routes = ["/", "/api/config", "/api/upload", "/api/tasks"]
        for route in expected_routes:
            if route in routes:
                print("  [PASS] Route exists: " + route)
            else:
                print("  [WARN] Route missing: " + route)
        
        return True
    except Exception as e:
        import traceback
        print("  [FAIL] " + str(e))
        traceback.print_exc()
        return False

def main():
    print("=" * 60)
    print("  VideoSubtitleAI Comprehensive Module Test (FIXED)")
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
        ("web_server_import", test_web_server_import),
    ]
    
    results = {}
    
    for name, test_func in tests:
        try:
            results[name] = test_func()
        except Exception as e:
            print("  [ERROR] Test " + name + " crashed: " + str(e))
            results[name] = False
    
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
    
    test_results['modules'] = results
    test_results['summary'] = {'total': len(results), 'passed': passed, 'failed': failed}
    
    return failed == 0

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
