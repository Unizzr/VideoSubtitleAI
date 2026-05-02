# -*- coding: utf-8 -*-
"""
测试新模块导入和基本功能
"""

import sys
import os
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

print("=" * 60)
print("    VideoSubtitleAI 新模块测试")
print("=" * 60)

errors = []

# 测试 1: subtitle_models
print("\n[1/7] 测试 subtitle_models.py...")
try:
    from subtitle_models import (
        SubtitleSegment, SubtitleStyle, SubtitleDocument,
        create_document_from_segments, create_default_style
    )
    print("  ✓ subtitle_models 导入成功")
    
    seg = SubtitleSegment(id=1, start=0.0, end=5.0, text="测试文本")
    print(f"  ✓ 创建 SubtitleSegment 成功: id={seg.id}, text={seg.text}")
    
    style = create_default_style()
    print(f"  ✓ 创建默认样式成功: font_name={style.font_name}, font_size={style.font_size}")
    
except Exception as e:
    print(f"  ✗ subtitle_models 测试失败: {e}")
    errors.append(f"subtitle_models: {e}")

# 测试 2: subtitle_translator
print("\n[2/7] 测试 subtitle_translator.py...")
try:
    from subtitle_translator import (
        SubtitleTranslator, TranslationBackend, get_translator,
        translate_segments_with_default, create_bilingual_document
    )
    print("  ✓ subtitle_translator 导入成功")
    
    translator = get_translator()
    print(f"  ✓ 获取翻译器成功: 后端={translator.preferred_backend.value}")
    print(f"  ✓ 翻译器可用: {'是' if translator.is_available() else '否 (仅测试模式)'}")
    
except Exception as e:
    print(f"  ✗ subtitle_translator 测试失败: {e}")
    errors.append(f"subtitle_translator: {e}")

# 测试 3: subtitle_editor
print("\n[3/7] 测试 subtitle_editor.py...")
try:
    from subtitle_editor import (
        SubtitleEditor, EditOperation, create_editor_from_segments
    )
    print("  ✓ subtitle_editor 导入成功")
    
    test_segments = [
        SubtitleSegment(id=0, start=0.0, end=3.0, text="第一句"),
        SubtitleSegment(id=1, start=3.0, end=6.0, text="第二句"),
    ]
    editor = create_editor_from_segments(test_segments)
    print(f"  ✓ 创建编辑器成功: segment_count={len(editor.document.segments)}")
    
    can_undo = editor.can_undo
    can_redo = editor.can_redo
    print(f"  ✓ 撤销/重做功能可用: can_undo={can_undo}, can_redo={can_redo}")
    
except Exception as e:
    print(f"  ✗ subtitle_editor 测试失败: {e}")
    errors.append(f"subtitle_editor: {e}")

# 测试 4: subtitle_exporter
print("\n[4/7] 测试 subtitle_exporter.py...")
try:
    from subtitle_exporter import (
        SubtitleExporter, SubtitleImporter,
        create_styled_ass_style, create_bilingual_style,
        hex_to_ass_color, ass_color_to_hex,
        SUPPORTED_EXPORT_FORMATS
    )
    print("  ✓ subtitle_exporter 导入成功")
    print(f"  ✓ 支持的格式: {list(SUPPORTED_EXPORT_FORMATS.keys())}")
    
    ass_color = hex_to_ass_color("#FFFFFF")
    print(f"  ✓ 颜色转换成功: #FFFFFF -> {ass_color}")
    
    hex_color, alpha = ass_color_to_hex("&H00FFFFFF")
    print(f"  ✓ 逆颜色转换成功: &H00FFFFFF -> {hex_color} (alpha={alpha})")
    
    style = create_styled_ass_style(
        font_name="Microsoft YaHei",
        font_size=48,
        primary_color="#FFD700",
        outline_color="#000000",
        outline_width=3,
    )
    print(f"  ✓ 创建自定义样式成功: font_size={style.font_size}")
    
except Exception as e:
    print(f"  ✗ subtitle_exporter 测试失败: {e}")
    errors.append(f"subtitle_exporter: {e}")

# 测试 5: subtitle_embedder
print("\n[5/7] 测试 subtitle_embedder.py...")
try:
    from subtitle_embedder import (
        SubtitleEmbedder, EmbeddingConfig, SubtitlePosition,
        create_embedding_config_from_style
    )
    print("  ✓ subtitle_embedder 导入成功")
    
    config = EmbeddingConfig(
        font_name="Microsoft YaHei",
        font_size=24,
        position=SubtitlePosition.BOTTOM,
        video_quality="high",
    )
    print(f"  ✓ 创建嵌入配置成功: position={config.position.value}")
    
    print(f"  ✓ 字幕位置选项: {[p.value for p in SubtitlePosition]}")
    print(f"  ✓ 质量预设: {list(SubtitleEmbedder.PRESET_QUALITY.keys())}")
    
except Exception as e:
    print(f"  ✗ subtitle_embedder 测试失败: {e}")
    errors.append(f"subtitle_embedder: {e}")

# 测试 6: language_detector
print("\n[6/7] 测试 language_detector.py...")
try:
    from language_detector import (
        LanguageDetector, MultilingualSpeechRecognizer,
        LANGUAGE_NAMES, is_chinese_text, is_english_text, classify_text_language
    )
    print("  ✓ language_detector 导入成功")
    
    chinese_text = "这是一段中文文本"
    english_text = "This is an English text"
    
    is_cn = is_chinese_text(chinese_text)
    is_en = is_english_text(english_text)
    print(f"  ✓ 中文检测: '{chinese_text}' -> {'是中文' if is_cn else '不是中文'}")
    print(f"  ✓ 英文检测: '{english_text}' -> {'是英文' if is_en else '不是英文'}")
    
    lang, conf = classify_text_language(chinese_text)
    print(f"  ✓ 语言分类: '{chinese_text}' -> lang={lang}, confidence={conf:.2%}")
    
    detector = LanguageDetector()
    result = detector.detect_language_from_text(chinese_text)
    print(f"  ✓ 增强检测: language={result.language}, confidence={result.confidence:.2%}")
    
    print(f"  ✓ 支持语言: {list(LANGUAGE_NAMES.keys())}")
    
except Exception as e:
    print(f"  ✗ language_detector 测试失败: {e}")
    errors.append(f"language_detector: {e}")

# 测试 7: video_subtitle_enhanced
print("\n[7/7] 测试 video_subtitle_enhanced.py...")
try:
    from video_subtitle_enhanced import (
        VideoSubtitleAIEnhanced, EnhancedProcessingResult
    )
    print("  ✓ video_subtitle_enhanced 导入成功")
    
    enhancer = VideoSubtitleAIEnhanced()
    print(f"  ✓ 创建增强版实例成功")
    
    preset_styles = enhancer.get_preset_styles()
    print(f"  ✓ 预设样式: {list(preset_styles.keys())}")
    
    supported_formats = enhancer.get_supported_formats()
    print(f"  ✓ 支持格式: {list(supported_formats.keys())}")
    
except Exception as e:
    print(f"  ✗ video_subtitle_enhanced 测试失败: {e}")
    errors.append(f"video_subtitle_enhanced: {e}")

# 总结
print("\n" + "=" * 60)
print("    测试完成")
print("=" * 60)

if errors:
    print(f"\n✗ 检测到 {len(errors)} 个错误:")
    for err in errors:
        print(f"  - {err}")
    sys.exit(1)
else:
    print("\n✓ 所有模块测试通过！")
    print("\n新增功能模块已就绪:")
    print("  1. subtitle_models.py     - 统一数据模型")
    print("  2. subtitle_translator.py  - 双语字幕翻译")
    print("  3. subtitle_editor.py      - 字幕编辑（撤销/重做）")
    print("  4. subtitle_exporter.py    - 多格式导出（SRT/ASS/VTT）")
    print("  5. subtitle_embedder.py    - 字幕硬嵌入（FFmpeg）")
    print("  6. language_detector.py    - 语言检测优化")
    print("  7. video_subtitle_enhanced.py - 增强版主模块")
    print("  8. main.py (已更新)        - 支持新命令行参数")
    
    print("\n使用示例:")
    print("  python main.py -i video.mp4 --bilingual --formats srt,ass")
    print("  python main.py -i video.mp4 --embed-video --style yellow")
    print("  python main.py --list-styles")
    print("  python main.py --list-formats")
    print("  python main.py --export-only -s existing.srt --formats ass,vtt")
    sys.exit(0)
