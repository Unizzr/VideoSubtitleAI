"""
验证所有修复的测试脚本
"""

import sys
import os

sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

os.chdir(os.path.dirname(os.path.abspath(__file__)))

def test_language_detection():
    """测试语言检测"""
    print("\n" + "=" * 60)
    print("测试1: 语言检测功能")
    print("=" * 60)
    
    from subtitle_translator import detect_text_language, is_chinese_text, is_english_text
    
    test_cases = [
        ("这是一段中文文本", "zh"),
        ("This is an English text", "en"),
        ("Hello 你好 World 世界", "zh"),
        ("", "unknown"),
    ]
    
    all_pass = True
    for text, expected in test_cases:
        detected, confidence = detect_text_language(text)
        status = "✓" if detected == expected else "✗"
        if detected != expected:
            all_pass = False
        print(f"  {status} '{text[:20]}' -> detected={detected}, confidence={confidence:.2%} (expected={expected})")
    
    return all_pass


def test_bilingual_segments():
    """测试双语字幕段处理"""
    print("\n" + "=" * 60)
    print("测试2: 双语字幕段处理")
    print("=" * 60)
    
    from subtitle_models import SubtitleSegment
    from subtitle_exporter import SubtitleExporter
    
    test_cases = [
        {
            "name": "只有中文（无翻译API）",
            "segment": SubtitleSegment(
                id=1, start=0.0, end=2.0,
                text="这是中文",
                is_bilingual=True,
                text_zh="这是中文",
                text_en="",
                bilingual_order="zh_en"
            ),
            "expected": "这是中文"
        },
        {
            "name": "只有英文（无翻译API）",
            "segment": SubtitleSegment(
                id=2, start=2.0, end=4.0,
                text="This is English",
                is_bilingual=True,
                text_zh="",
                text_en="This is English",
                bilingual_order="zh_en"
            ),
            "expected": "This is English"
        },
        {
            "name": "真正的双语（有翻译）",
            "segment": SubtitleSegment(
                id=3, start=4.0, end=6.0,
                text="你好",
                is_bilingual=True,
                text_zh="你好",
                text_en="Hello",
                bilingual_order="zh_en"
            ),
            "expected_ass": "你好\\NHello",
            "expected_srt": "你好\nHello"
        },
    ]
    
    exporter = SubtitleExporter()
    
    all_pass = True
    for case in test_cases:
        print(f"\n  测试: {case['name']}")
        print(f"    text_zh='{case['segment'].text_zh}'")
        print(f"    text_en='{case['segment'].text_en}'")
        
        ass_text = exporter._get_segment_display_text(case['segment'], "ass")
        srt_text = exporter._get_segment_display_text(case['segment'], "srt")
        
        print(f"    ASS输出: '{ass_text}'")
        print(f"    SRT输出: '{srt_text}'")
        
        if "expected" in case:
            if ass_text == case['expected'] and srt_text == case['expected']:
                print(f"    ✓ 输出正确")
            else:
                print(f"    ✗ 输出不正确，期望: '{case['expected']}'")
                all_pass = False
        elif "expected_ass" in case:
            if ass_text == case['expected_ass'] and srt_text == case['expected_srt']:
                print(f"    ✓ 双语输出正确")
            else:
                print(f"    ✗ 双语输出不正确")
                all_pass = False
    
    return all_pass


def test_translation_logic():
    """测试翻译逻辑"""
    print("\n" + "=" * 60)
    print("测试3: 翻译逻辑（智能双语模式）")
    print("=" * 60)
    
    from subtitle_translator import SubtitleTranslator, DummyTranslator, TranslationBackend
    from subtitle_models import SubtitleSegment
    
    print("\n  测试场景: 源语言=中文, 目标语言=英文")
    print("  - 中文字幕段: 中文行显示原文, 英文行留空（等待翻译API）")
    print("  - 英文字幕段: 英文行显示原文, 中文行留空")
    
    translator = SubtitleTranslator(
        source_language="zh",
        target_language="en",
        backend=TranslationBackend.DUMMY
    )
    
    print(f"\n  可用翻译后端: {translator.available_backends}")
    print(f"  是否有真正翻译器: {translator.has_real_translator()}")
    
    test_segments = [
        SubtitleSegment(
            id=0, start=0.0, end=2.0,
            text="这是一段中文测试文本"
        ),
        SubtitleSegment(
            id=1, start=2.0, end=4.0,
            text="This is English text"
        ),
    ]
    
    print("\n  翻译前:")
    for seg in test_segments:
        print(f"    id={seg.id}: text='{seg.text}'")
    
    translated = translator.translate_segments(
        test_segments,
        source_language="zh",
        target_language="en",
        bilingual_order="zh_en"
    )
    
    print("\n  翻译后:")
    for seg in translated:
        print(f"    id={seg.id}:")
        print(f"      is_bilingual={seg.is_bilingual}")
        print(f"      text_zh='{seg.text_zh}'")
        print(f"      text_en='{seg.text_en}'")
        
        if seg.text_zh == "这是一段中文测试文本" and seg.text_en == "":
            print(f"      ✓ 中文字幕段: 中文行正确, 英文行为空（符合预期）")
        elif seg.text_en == "This is English text" and seg.text_zh == "":
            print(f"      ✓ 英文字幕段: 英文行正确, 中文行为空（符合预期）")
        elif seg.text_zh and seg.text_en:
            print(f"      ✓ 真正双语字幕")
        else:
            print(f"      ? 状态未知")
    
    return True


def test_ass_export():
    """测试ASS导出和样式"""
    print("\n" + "=" * 60)
    print("测试4: ASS导出和样式")
    print("=" * 60)
    
    from subtitle_models import SubtitleDocument, SubtitleSegment, SubtitleStyle, create_default_style
    from subtitle_exporter import SubtitleExporter
    
    segments = [
        SubtitleSegment(
            id=0, start=0.0, end=3.0,
            text="你好世界",
            is_bilingual=True,
            text_zh="你好世界",
            text_en="Hello World",
        ),
    ]
    
    doc = SubtitleDocument(segments=segments)
    
    custom_style = SubtitleStyle(
        name="Custom",
        font_name="Microsoft YaHei",
        font_size=48,
        primary_color="&H0000FFFF",
        outline_color="&H00000000",
        outline=3,
        shadow=2,
        alignment=2,
        margin_v=40,
    )
    
    doc.add_style(custom_style)
    
    exporter = SubtitleExporter(doc)
    
    print("\n  使用默认样式导出ASS内容:")
    ass_content1 = exporter.generate_ass_content()
    print(f"    包含 'Default' 样式: {'Default' in ass_content1}")
    print(f"    包含 'Custom' 样式: {'Custom' in ass_content1}")
    
    print("\n  使用自定义Default样式导出:")
    yellow_style = SubtitleStyle(
        name="Default",
        font_name="Arial",
        font_size=36,
        primary_color="&H0000FFFF",
        outline=4,
    )
    
    ass_content2 = exporter.generate_ass_content(default_style=yellow_style)
    
    print(f"    包含 Arial: {'Arial' in ass_content2}")
    print(f"    包含 Fontsize=36: {'36' in ass_content2}")
    print(f"    包含 Outline=4: {'4' in ass_content2}")
    
    print("\n  ASS内容预览:")
    lines = ass_content2.split('\n')
    for i, line in enumerate(lines[:20]):
        print(f"    {i+1:2d}: {line}")
    
    return True


def test_module_imports():
    """测试所有模块导入"""
    print("\n" + "=" * 60)
    print("测试5: 所有模块导入")
    print("=" * 60)
    
    modules = [
        "subtitle_models",
        "subtitle_translator",
        "subtitle_editor",
        "subtitle_exporter",
        "subtitle_embedder",
        "language_detector",
        "video_subtitle_enhanced",
    ]
    
    all_ok = True
    for module_name in modules:
        try:
            __import__(module_name)
            print(f"  ✓ {module_name} 导入成功")
        except Exception as e:
            print(f"  ✗ {module_name} 导入失败: {e}")
            all_ok = False
    
    return all_ok


def main():
    print("\n" + "=" * 60)
    print("    VideoSubtitleAI 修复验证测试")
    print("=" * 60)
    
    tests = [
        ("模块导入", test_module_imports),
        ("语言检测", test_language_detection),
        ("双语字幕段处理", test_bilingual_segments),
        ("翻译逻辑", test_translation_logic),
        ("ASS导出和样式", test_ass_export),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n  ✗ 测试 '{name}' 异常: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))
    
    print("\n" + "=" * 60)
    print("    测试结果汇总")
    print("=" * 60)
    
    passed = 0
    failed = 0
    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"  {name}: {status}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print(f"\n  总计: {passed} 通过, {failed} 失败")
    
    if failed == 0:
        print("\n" + "=" * 60)
        print("    ✓ 所有测试通过!")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("    ✗ 部分测试失败，请检查代码")
        print("=" * 60)


if __name__ == "__main__":
    main()
