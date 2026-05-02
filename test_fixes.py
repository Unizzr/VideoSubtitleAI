"""
验证修复的核心功能
"""
import sys
import os
from pathlib import Path
import json

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

def test_subtitle_document_to_json():
    print("测试 1: SubtitleDocument.to_json() 方法")
    try:
        from subtitle_models import SubtitleDocument, SubtitleSegment, create_document_from_segments
        
        test_segments = [
            {'id': 0, 'start': 0.0, 'end': 2.5, 'text': '你好，世界'},
            {'id': 1, 'start': 2.5, 'end': 5.0, 'text': '这是一个测试'},
        ]
        
        doc = create_document_from_segments(test_segments)
        print(f"  创建文档: {len(doc.segments)} 段")
        
        json_str = doc.to_json()
        print(f"  to_json() 成功: {len(json_str)} 字符")
        
        data = json.loads(json_str)
        print(f"  JSON 解析成功: segments={len(data.get('segments', []))}")
        
        print("  [PASS]")
        return True
    except Exception as e:
        import traceback
        print(f"  [FAIL] {e}")
        traceback.print_exc()
        return False

def test_bilingual_subtitles():
    print("\n测试 2: 双语字幕功能")
    try:
        from subtitle_translator import (
            DummyTranslator,
            detect_text_language,
            translate_segments_with_default,
        )
        
        test_text_zh = "你好，这是一个测试句子。"
        test_text_en = "Hello, this is a test sentence."
        
        lang, conf = detect_text_language(test_text_zh)
        print(f"  检测中文: {lang}")
        
        lang, conf = detect_text_language(test_text_en)
        print(f"  检测英文: {lang}")
        
        dummy = DummyTranslator(source_language='zh', target_language='en', mode="smart_bilingual")
        result = dummy.translate(test_text_zh)
        print(f"  中文翻译结果: translated_text='{result.translated_text}', success={result.success}")
        
        test_segments = [
            {'id': 0, 'start': 0.0, 'end': 2.0, 'text': '你好，世界'},
            {'id': 1, 'start': 2.0, 'end': 4.0, 'text': 'Hello World'},
        ]
        
        translated = translate_segments_with_default(
            segments=test_segments,
            source_language='zh',
            target_language='en',
        )
        
        print(f"  双语字幕生成: {len(translated)} 段")
        for seg in translated:
            if hasattr(seg, 'is_bilingual') and seg.is_bilingual:
                print(f"    段 {seg.id}: bilingual={seg.is_bilingual}")
                print(f"      text_zh='{seg.text_zh}'")
                print(f"      text_en='{seg.text_en}'")
        
        print("  [PASS]")
        return True
    except Exception as e:
        import traceback
        print(f"  [FAIL] {e}")
        traceback.print_exc()
        return False

def test_task_duration():
    print("\n测试 3: 任务处理时间计算")
    try:
        from web.tasks import ProcessingTask, TaskStatus
        from datetime import datetime, timedelta
        
        task = ProcessingTask(
            task_id="test-123",
            input_files=["test.mp4"],
        )
        
        task.mark_started()
        print(f"  任务开始: status={task.status.value}")
        
        task.mark_completed({'success': True})
        print(f"  任务完成: status={task.status.value}")
        
        duration = task.duration
        print(f"  处理时间: {duration:.2f} 秒")
        
        task_dict = task.to_dict()
        print(f"  to_dict() 包含 duration: {'duration' in task_dict}")
        print(f"  duration 值: {task_dict.get('duration')}")
        
        print("  [PASS]")
        return True
    except Exception as e:
        import traceback
        print(f"  [FAIL] {e}")
        traceback.print_exc()
        return False

def test_bilingual_export():
    print("\n测试 4: 双语字幕导出")
    try:
        from subtitle_models import SubtitleDocument, SubtitleSegment
        from subtitle_exporter import SubtitleExporter
        
        seg1 = SubtitleSegment(
            id=0, start=0.0, end=2.0,
            text='你好世界',
            text_zh='你好世界',
            text_en='Hello World',
            is_bilingual=True,
        )
        
        seg2 = SubtitleSegment(
            id=1, start=2.0, end=4.0,
            text='测试句子',
            text_zh='测试句子',
            text_en='Test sentence',
            is_bilingual=True,
        )
        
        doc = SubtitleDocument(segments=[seg1, seg2])
        doc.is_bilingual = True
        
        exporter = SubtitleExporter(doc)
        srt_content = exporter.generate_srt_content()
        
        print(f"  SRT 内容生成: {len(srt_content)} 字符")
        print("  内容预览:")
        for line in srt_content.split('\n')[:15]:
            print(f"    {line}")
        
        print("  [PASS]")
        return True
    except Exception as e:
        import traceback
        print(f"  [FAIL] {e}")
        traceback.print_exc()
        return False

def run_all_tests():
    print("=" * 60)
    print("VideoSubtitleAI 修复验证测试")
    print("=" * 60)
    
    results = {}
    
    results['to_json'] = test_subtitle_document_to_json()
    results['bilingual'] = test_bilingual_subtitles()
    results['duration'] = test_task_duration()
    results['export'] = test_bilingual_export()
    
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for name, result in results.items():
        status = "PASS" if result else "FAIL"
        print(f"  {name}: {status}")
    
    print(f"\n总计: {passed}/{total} 通过")
    
    if passed == total:
        print("\n所有修复验证通过！")
        return True
    else:
        print("\n部分测试失败，请检查修复")
        return False

if __name__ == "__main__":
    run_all_tests()
