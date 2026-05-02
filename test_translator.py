"""
测试本地翻译模型
"""
import sys
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

def test_local_translator():
    print("=" * 60)
    print("测试本地翻译模型 (LocalModelTranslator)")
    print("=" * 60)
    
    try:
        from subtitle_translator import LocalModelTranslator, detect_text_language
        
        print("\n1. 检查依赖...")
        import importlib.util
        transformers_ok = importlib.util.find_spec("transformers") is not None
        torch_ok = importlib.util.find_spec("torch") is not None
        sentencepiece_ok = importlib.util.find_spec("sentencepiece") is not None
        sacremoses_ok = importlib.util.find_spec("sacremoses") is not None
        
        print(f"   transformers: {'OK' if transformers_ok else 'MISSING'}")
        print(f"   torch: {'OK' if torch_ok else 'MISSING'}")
        print(f"   sentencepiece: {'OK' if sentencepiece_ok else 'MISSING'}")
        print(f"   sacremoses: {'OK' if sacremoses_ok else 'MISSING'}")
        
        if not all([transformers_ok, torch_ok, sentencepiece_ok, sacremoses_ok]):
            print("\n   [ERROR] 缺少必要依赖")
            return False
        
        print("\n2. 初始化翻译器 (zh -> en)...")
        print("   注意：首次运行会下载模型 (约 300MB)，请耐心等待...")
        
        translator = LocalModelTranslator(
            source_language='zh',
            target_language='en',
            device='cpu'
        )
        
        print(f"   初始化状态: is_initialized={translator.is_initialized}")
        print(f"   是否真实模型: real_model={translator._real_model}")
        
        if not translator.is_initialized or not translator._real_model:
            print("\n   [WARNING] 本地模型未加载成功")
            return False
        
        print(f"\n3. 测试中文->英文翻译...")
        
        test_texts_zh = [
            "你好，世界",
            "这是一个测试句子",
            "我爱人工智能",
        ]
        
        for text in test_texts_zh:
            result = translator.translate(text)
            print(f"\n   原文: {text}")
            print(f"   译文: {result.translated_text}")
            print(f"   成功: {result.success}, 后端: {result.backend}")
        
        print(f"\n4. 测试英文->中文翻译...")
        
        translator_en_zh = LocalModelTranslator(
            source_language='en',
            target_language='zh',
            device='cpu'
        )
        
        test_texts_en = [
            "Hello, world",
            "This is a test sentence",
            "I love artificial intelligence",
        ]
        
        for text in test_texts_en:
            result = translator_en_zh.translate(text)
            print(f"\n   原文: {text}")
            print(f"   译文: {result.translated_text}")
            print(f"   成功: {result.success}, 后端: {result.backend}")
        
        print("\n" + "=" * 60)
        print("[PASS] 本地翻译模型测试成功！")
        print("=" * 60)
        return True
        
    except Exception as e:
        import traceback
        print(f"\n[ERROR] {e}")
        traceback.print_exc()
        return False


def test_subtitle_translator_with_local():
    print("\n" + "=" * 60)
    print("测试 SubtitleTranslator 集成本地模型")
    print("=" * 60)
    
    try:
        from subtitle_translator import SubtitleTranslator, TranslationBackend, translate_segments_with_default
        
        print("\n1. 创建 SubtitleTranslator 实例 (使用 AUTO 后端)...")
        
        translator = SubtitleTranslator(
            source_language='zh',
            target_language='en',
            backend=TranslationBackend.AUTO
        )
        
        print(f"   可用后端: {translator.available_backends}")
        print(f"   是否有真实翻译器: {translator.has_real_translator()}")
        print(f"   首选后端: {translator.preferred_backend}")
        
        print("\n2. 测试 translate_segments_with_default...")
        
        test_segments = [
            {'id': 0, 'start': 0.0, 'end': 2.0, 'text': '你好，世界'},
            {'id': 1, 'start': 2.0, 'end': 4.0, 'text': '这是一个测试'},
            {'id': 2, 'start': 4.0, 'end': 6.0, 'text': 'Hello World'},
        ]
        
        translated = translate_segments_with_default(
            segments=test_segments,
            source_language='zh',
            target_language='en',
        )
        
        print(f"\n   翻译结果 ({len(translated)} 段):")
        for seg in translated:
            if hasattr(seg, 'is_bilingual') and seg.is_bilingual:
                print(f"\n   段 {seg.id}:")
                print(f"     text_zh: {seg.text_zh}")
                print(f"     text_en: {seg.text_en}")
                print(f"     bilingual: {seg.is_bilingual}")
        
        print("\n" + "=" * 60)
        print("[PASS] SubtitleTranslator 集成测试成功！")
        print("=" * 60)
        return True
        
    except Exception as e:
        import traceback
        print(f"\n[ERROR] {e}")
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_local_translator()
    if success:
        test_subtitle_translator_with_local()
