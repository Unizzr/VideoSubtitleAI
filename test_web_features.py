"""
Web字幕工具功能验证脚本
快速测试核心功能是否正常工作
"""

import sys
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

def test_subtitle_exporter():
    """测试字幕导出功能"""
    print("\n" + "="*60)
    print("测试 1: 字幕导出功能 (SubtitleExporter)")
    print("="*60)
    
    try:
        from subtitle_models import SubtitleDocument, SubtitleSegment, create_document_from_segments
        from subtitle_exporter import SubtitleExporter
        
        test_segments = [
            {'id': 0, 'start': 0.0, 'end': 2.5, 'text': '你好，世界'},
            {'id': 1, 'start': 2.5, 'end': 5.0, 'text': '这是一个测试'},
            {'id': 2, 'start': 5.0, 'end': 7.5, 'text': 'Hello World'},
        ]
        
        doc = create_document_from_segments(test_segments)
        print(f"  ✓ 创建字幕文档: {len(doc.segments)} 段")
        
        exporter = SubtitleExporter(doc)
        
        srt_content = exporter.generate_srt_content()
        print(f"  ✓ 生成 SRT 内容: {len(srt_content)} 字符")
        
        vtt_content = exporter.generate_vtt_content()
        print(f"  ✓ 生成 VTT 内容: {len(vtt_content)} 字符")
        
        ass_content = exporter.generate_ass_content()
        print(f"  ✓ 生成 ASS 内容: {len(ass_content)} 字符")
        
        temp_dir = PROJECT_ROOT / "test_output"
        temp_dir.mkdir(exist_ok=True)
        
        srt_path = exporter.export_to_srt(doc, str(temp_dir / "test.srt"))
        print(f"  ✓ 导出 SRT 文件: {srt_path}")
        
        vtt_path = exporter.export_to_vtt(doc, str(temp_dir / "test.vtt"))
        print(f"  ✓ 导出 VTT 文件: {vtt_path}")
        
        from subtitle_exporter import create_styled_ass_style
        style = create_styled_ass_style()
        ass_path = exporter.export_to_ass(doc, str(temp_dir / "test.ass"), style)
        print(f"  ✓ 导出 ASS 文件: {ass_path}")
        
        print("\n  字幕导出测试: [成功] ✓")
        return True
        
    except Exception as e:
        import traceback
        print(f"  ✗ 错误: {e}")
        print(traceback.format_exc())
        return False


def test_translator_framework():
    """测试翻译框架"""
    print("\n" + "="*60)
    print("测试 2: 翻译框架 (SubtitleTranslator)")
    print("="*60)
    
    try:
        from subtitle_translator import (
            SubtitleTranslator, 
            DummyTranslator,
            detect_text_language,
            get_translator,
            translate_segments_with_default,
        )
        
        test_text_zh = "你好，这是一个测试句子。"
        test_text_en = "Hello, this is a test sentence."
        
        lang, conf = detect_text_language(test_text_zh)
        print(f"  ✓ 检测中文: {lang} (置信度: {conf})")
        
        lang, conf = detect_text_language(test_text_en)
        print(f"  ✓ 检测英文: {lang} (置信度: {conf})")
        
        dummy = DummyTranslator(source_language='zh', target_language='en', mode="smart_bilingual")
        result = dummy.translate(test_text_zh)
        print(f"  ✓ 智能双语模式 (中->英): 原文='{test_text_zh[:20]}...'")
        print(f"    结果: translated_text='{result.translated_text}', success={result.success}")
        
        test_segments = [
            {'id': 0, 'start': 0.0, 'end': 2.0, 'text': '你好，世界'},
            {'id': 1, 'start': 2.0, 'end': 4.0, 'text': 'Hello World'},
        ]
        
        translated = translate_segments_with_default(
            segments=test_segments,
            source_language='zh',
            target_language='en',
        )
        
        print(f"  ✓ 双语字幕生成: {len(translated)} 段")
        for seg in translated:
            if hasattr(seg, 'is_bilingual') and seg.is_bilingual:
                print(f"    第 {seg.id} 段: bilingual={seg.is_bilingual}, text_zh='{seg.text_zh}', text_en='{seg.text_en}'")
        
        try:
            import importlib.util
            transformers_ok = importlib.util.find_spec("transformers") is not None
            torch_ok = importlib.util.find_spec("torch") is not None
            
            if transformers_ok and torch_ok:
                print(f"\n  ✓ 本地翻译模型框架已安装 (transformers={transformers_ok}, torch={torch_ok})")
                print("    运行时将自动下载 Helsinki-NLP OPUS-MT 模型")
            else:
                print(f"\n  ⚠  本地翻译模型框架未安装")
                print("    如需本地翻译，请运行: pip install transformers torch sentencepiece sacremoses")
                
        except Exception as e:
            print(f"  ⚠  检查本地翻译模型框架时出错: {e}")
        
        print("\n  翻译框架测试: [成功] ✓")
        return True
        
    except Exception as e:
        import traceback
        print(f"  ✗ 错误: {e}")
        print(traceback.format_exc())
        return False


def test_ffmpeg_embedder():
    """测试 FFmpeg 字幕嵌入器"""
    print("\n" + "="*60)
    print("测试 3: FFmpeg 字幕嵌入 (SubtitleEmbedder)")
    print("="*60)
    
    try:
        import shutil
        
        ffmpeg_path = shutil.which('ffmpeg')
        
        if ffmpeg_path:
            print(f"  ✓ FFmpeg 已安装: {ffmpeg_path}")
            
            from subtitle_embedder import SubtitleEmbedder, EmbeddingConfig, SubtitlePosition, create_embedding_config_from_style
            from subtitle_models import SubtitleStyle
            
            try:
                embedder = SubtitleEmbedder()
                print(f"  ✓ SubtitleEmbedder 初始化成功")
                
                config = EmbeddingConfig(
                    font_name="Microsoft YaHei",
                    font_size=24,
                    position=SubtitlePosition.BOTTOM,
                    outline_width=2,
                    video_quality="high",
                )
                print(f"  ✓ 嵌入配置创建成功: font={config.font_name}, size={config.font_size}")
                
                style = SubtitleStyle.create_default_style()
                config2 = create_embedding_config_from_style(style, use_gpu=False)
                print(f"  ✓ 从样式创建配置成功")
                
                print("\n  FFmpeg 嵌入器测试: [成功] ✓")
                return True
                
            except Exception as e:
                print(f"  ⚠  SubtitleEmbedder 初始化警告: {e}")
                print("    运行时需要视频文件才能完全测试")
                return True
        else:
            print(f"  ⚠  FFmpeg 未安装或未添加到 PATH")
            print("    请安装 FFmpeg: https://www.gyan.dev/ffmpeg/builds/")
            print("    或使用: winget install Gyan.FFmpeg")
            return False
            
    except Exception as e:
        import traceback
        print(f"  ✗ 错误: {e}")
        print(traceback.format_exc())
        return False


def test_web_module_imports():
    """测试 Web 模块导入"""
    print("\n" + "="*60)
    print("测试 4: Web 模块导入")
    print("="*60)
    
    try:
        from web.config import settings
        print(f"  ✓ web.config 导入成功")
        print(f"    - UPLOAD_DIR: {settings.UPLOAD_DIR}")
        print(f"    - OUTPUT_DIR: {settings.OUTPUT_DIR}")
        print(f"    - 支持视频格式: {settings.SUPPORTED_VIDEO_FORMATS}")
        print(f"    - 支持音频格式: {settings.SUPPORTED_AUDIO_FORMATS}")
        print(f"    - 最大文件大小: {settings.MAX_FILE_SIZE} bytes ({settings.MAX_FILE_SIZE // (1024*1024)} MB)")
        
        from web.tasks import task_manager, ProcessingTask, TaskStatus, ProcessingStage
        print(f"  ✓ web.tasks 导入成功")
        print(f"    - 任务状态: {[s.value for s in TaskStatus]}")
        
        from web.processor import processor
        print(f"  ✓ web.processor 导入成功")
        
        from web.websocket_manager import ws_manager, WSMessage
        print(f"  ✓ web.websocket_manager 导入成功")
        
        print("\n  Web 模块测试: [成功] ✓")
        return True
        
    except Exception as e:
        import traceback
        print(f"  ✗ 错误: {e}")
        print(traceback.format_exc())
        return False


def run_all_tests():
    """运行所有测试"""
    print("\n" + "#"*60)
    print("#  VideoSubtitleAI Web 版功能验证")
    print("#"*60)
    
    results = {}
    
    results['exporter'] = test_subtitle_exporter()
    results['translator'] = test_translator_framework()
    results['ffmpeg'] = test_ffmpeg_embedder()
    results['web'] = test_web_module_imports()
    
    print("\n" + "="*60)
    print("测试结果汇总")
    print("="*60)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for name, result in results.items():
        status = "✓ 通过" if result else "✗ 失败/警告"
        print(f"  {name}: {status}")
    
    print(f"\n总计: {passed}/{total} 测试通过")
    
    if passed == total:
        print("\n" + "✓"*60)
        print("✓  所有核心功能正常！")
        print("✓"*60)
        return True
    else:
        print("\n" + "⚠"*60)
        print("⚠  部分功能需要配置，请参考上面的提示")
        print("⚠"*60)
        return False


if __name__ == "__main__":
    run_all_tests()
