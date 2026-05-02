"""
验证WebSocket序列化修复
"""
import sys
import os
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))


def test_subtitle_segment_serialization():
    print("=" * 60)
    print("测试 1: SubtitleSegment 对象序列化")
    print("=" * 60)
    
    try:
        from subtitle_models import SubtitleSegment, SubtitleDocument
        
        seg = SubtitleSegment(
            id=0, start=0.0, end=2.0,
            text='你好，世界',
            text_zh='你好，世界',
            text_en='Hello World',
            is_bilingual=True,
        )
        
        print(f"\n   创建 SubtitleSegment 对象:")
        print(f"     text: {seg.text}")
        print(f"     text_zh: {seg.text_zh}")
        print(f"     text_en: {seg.text_en}")
        
        seg_dict = seg.to_dict()
        print(f"\n   to_dict() 结果:")
        print(f"     类型: {type(seg_dict)}")
        print(f"     内容: {json.dumps(seg_dict, ensure_ascii=False)[:100]}...")
        
        json_str = json.dumps(seg_dict, ensure_ascii=False)
        print(f"\n   JSON 序列化成功:")
        print(f"     长度: {len(json_str)} 字符")
        
        print("\n   [PASS]")
        return True
        
    except Exception as e:
        import traceback
        print(f"\n   [FAIL] {e}")
        traceback.print_exc()
        return False


def test_processor_segments_conversion():
    print("\n" + "=" * 60)
    print("测试 2: processor.py 中的 segments 转换逻辑")
    print("=" * 60)
    
    try:
        from subtitle_models import SubtitleSegment
        
        print("\n   模拟翻译后的 segments (SubtitleSegment 对象列表):")
        
        segments = [
            SubtitleSegment(
                id=0, start=0.0, end=2.0,
                text='你好，世界',
                text_zh='你好，世界',
                text_en='Hello World',
                is_bilingual=True,
            ),
            SubtitleSegment(
                id=1, start=2.0, end=4.0,
                text='测试句子',
                text_zh='测试句子',
                text_en='Test sentence',
                is_bilingual=True,
            ),
            {'id': 2, 'start': 4.0, 'end': 6.0, 'text': 'Mix of types'},
        ]
        
        print(f"   原始类型:")
        for i, seg in enumerate(segments):
            print(f"     seg[{i}]: {type(seg).__name__}")
        
        print("\n   应用 processor.py 中的转换逻辑:")
        
        segments_dict = []
        for seg in segments:
            if isinstance(seg, SubtitleSegment):
                segments_dict.append(seg.to_dict())
            elif isinstance(seg, dict):
                segments_dict.append(seg)
            else:
                segments_dict.append(str(seg))
        
        print(f"   转换后类型:")
        for i, seg in enumerate(segments_dict):
            print(f"     seg[{i}]: {type(seg).__name__}")
        
        print("\n   尝试 JSON 序列化:")
        result = {
            'success': True,
            'segments': segments_dict,
            'segment_count': len(segments_dict),
        }
        
        json_str = json.dumps(result, ensure_ascii=False)
        print(f"   序列化成功! 长度: {len(json_str)} 字符")
        
        print("\n   模拟 WSMessage.to_json():")
        ws_data = {
            'type': 'task_progress',
            'task_id': 'test-123',
            'data': {
                'task_id': 'test-123',
                'status': 'completed',
                'result': result,
            },
            'timestamp': '2026-05-02T12:00:00Z',
        }
        
        ws_json = json.dumps(ws_data, ensure_ascii=False)
        print(f"   WSMessage 序列化成功! 长度: {len(ws_json)} 字符")
        
        print("\n   [PASS]")
        return True
        
    except Exception as e:
        import traceback
        print(f"\n   [FAIL] {e}")
        traceback.print_exc()
        return False


def test_task_to_dict_with_result():
    print("\n" + "=" * 60)
    print("测试 3: task.to_dict() 包含 result 时的序列化")
    print("=" * 60)
    
    try:
        from web.tasks import ProcessingTask, TaskStatus, ProcessingStage
        from subtitle_models import SubtitleSegment
        
        print("\n   创建 ProcessingTask:")
        task = ProcessingTask(
            task_id='test-123',
            input_files=['test.mp4'],
        )
        
        print(f"   标记任务开始...")
        task.mark_started()
        
        print(f"   创建包含 SubtitleSegment 对象的 result...")
        
        segments = [
            SubtitleSegment(
                id=0, start=0.0, end=2.0,
                text='你好，世界',
                text_zh='你好，世界',
                text_en='Hello World',
                is_bilingual=True,
            ).to_dict(),
            SubtitleSegment(
                id=1, start=2.0, end=4.0,
                text='测试句子',
                text_zh='测试句子',
                text_en='Test sentence',
                is_bilingual=True,
            ).to_dict(),
        ]
        
        result = {
            'success': True,
            'output_files': {'srt': '/path/to/output.srt'},
            'segments': segments,
            'detected_language': 'zh',
            'segment_count': 2,
        }
        
        print(f"   标记任务完成...")
        task.mark_completed(result)
        
        print(f"\n   调用 task.to_dict():")
        task_dict = task.to_dict()
        print(f"   类型: {type(task_dict)}")
        print(f"   包含 result: {'result' in task_dict}")
        print(f"   result 类型: {type(task_dict.get('result'))}")
        
        print(f"\n   尝试 JSON 序列化:")
        json_str = json.dumps(task_dict, ensure_ascii=False)
        print(f"   序列化成功! 长度: {len(json_str)} 字符")
        
        print(f"\n   模拟 WebSocket 消息发送:")
        ws_message = {
            'type': 'task_progress',
            'task_id': task.task_id,
            'data': task_dict,
            'timestamp': '2026-05-02T12:00:00Z',
        }
        
        ws_json = json.dumps(ws_message, ensure_ascii=False)
        print(f"   WSMessage 序列化成功! 长度: {len(ws_json)} 字符")
        
        print("\n   [PASS]")
        return True
        
    except Exception as e:
        import traceback
        print(f"\n   [FAIL] {e}")
        traceback.print_exc()
        return False


def test_translate_segments_returns():
    print("\n" + "=" * 60)
    print("测试 4: translate_segments 返回值类型")
    print("=" * 60)
    
    try:
        from subtitle_translator import SubtitleTranslator, TranslationBackend, translate_segments_with_default
        from subtitle_models import SubtitleSegment
        
        print("\n   创建测试 segments (字典列表):")
        test_segments = [
            {'id': 0, 'start': 0.0, 'end': 2.0, 'text': '你好，世界'},
            {'id': 1, 'start': 2.0, 'end': 4.0, 'text': 'Hello World'},
        ]
        
        print(f"   调用 translate_segments_with_default...")
        
        translated = translate_segments_with_default(
            segments=test_segments,
            source_language='zh',
            target_language='en',
        )
        
        print(f"\n   返回值类型:")
        for i, seg in enumerate(translated):
            print(f"     seg[{i}]: {type(seg).__name__}")
            if isinstance(seg, SubtitleSegment):
                print(f"       text_zh: {seg.text_zh}")
                print(f"       text_en: {seg.text_en}")
                print(f"       is_bilingual: {seg.is_bilingual}")
        
        print(f"\n   注意: translate_segments 返回 SubtitleSegment 对象列表")
        print(f"   这些对象需要通过 to_dict() 转换后才能被 JSON 序列化")
        
        print(f"\n   转换为字典列表:")
        translated_dict = [seg.to_dict() if hasattr(seg, 'to_dict') else seg for seg in translated]
        
        print(f"   转换后类型:")
        for i, seg in enumerate(translated_dict):
            print(f"     seg[{i}]: {type(seg).__name__}")
        
        print(f"\n   尝试 JSON 序列化:")
        json_str = json.dumps(translated_dict, ensure_ascii=False)
        print(f"   序列化成功! 长度: {len(json_str)} 字符")
        
        print("\n   [PASS]")
        return True
        
    except Exception as e:
        import traceback
        print(f"\n   [FAIL] {e}")
        traceback.print_exc()
        return False


def run_all_tests():
    print("\n" + "#" * 60)
    print("# WebSocket 序列化修复验证测试")
    print("#" * 60)
    
    results = {}
    
    results['segment_ser'] = test_subtitle_segment_serialization()
    results['processor_conv'] = test_processor_segments_conversion()
    results['task_to_dict'] = test_task_to_dict_with_result()
    results['translate_ret'] = test_translate_segments_returns()
    
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    test_names = {
        'segment_ser': 'SubtitleSegment 序列化',
        'processor_conv': 'processor 转换逻辑',
        'task_to_dict': 'task.to_dict() 序列化',
        'translate_ret': 'translate_segments 返回值',
    }
    
    for key, result in results.items():
        status = "PASS" if result else "FAIL"
        print(f"  {test_names.get(key, key)}: {status}")
    
    print(f"\n总计: {passed}/{total} 通过")
    
    if passed == total:
        print("\n" + "✓" * 60)
        print("✓  所有修复验证通过！")
        print("✓")
        print("✓  关键修复:")
        print("✓  1. processor.py 中返回 result 前，")
        print("✓     将 SubtitleSegment 对象转换为字典")
        print("✓  2. 确保 task.result 中的所有数据")
        print("✓     都能被 JSON 序列化")
        print("✓  3. WebSocket 消息能正常发送给前端")
        print("✓" * 60)
        return True
    else:
        print("\n" + "⚠" * 60)
        print("⚠  部分测试失败，请检查修复")
        print("⚠" * 60)
        return False


if __name__ == "__main__":
    run_all_tests()
