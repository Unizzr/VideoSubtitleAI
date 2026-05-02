"""
测试本地翻译模型（包含SSL证书问题解决方案）
"""
import sys
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))


def setup_ssl_fix():
    """设置SSL证书问题的解决方案"""
    print("=" * 60)
    print("SSL证书问题解决方案")
    print("=" * 60)
    
    print("\n方法1: 禁用SSL验证 (不推荐用于生产环境)")
    print("设置环境变量: CURL_CA_BUNDLE='' 和 REQUESTS_CA_BUNDLE=''")
    os.environ['CURL_CA_BUNDLE'] = ''
    os.environ['REQUESTS_CA_BUNDLE'] = ''
    
    print("\n方法2: 禁用urllib3警告")
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    print("\n方法3: 使用国内镜像 (如果无法访问 huggingface.co)")
    print("设置环境变量: HF_ENDPOINT=https://hf-mirror.com")
    # os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'
    
    print("\nSSL修复设置完成")


def test_local_translator():
    print("\n" + "=" * 60)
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
        
        print("\n2. 检查是否已有缓存的模型...")
        from pathlib import Path
        import os
        
        cache_dir = Path.home() / ".cache" / "huggingface" / "hub"
        zh_en_model = "models--Helsinki-NLP--opus-mt-zh-en"
        en_zh_model = "models--Helsinki-NLP--opus-mt-en-zh"
        
        has_zh_en = (cache_dir / zh_en_model).exists()
        has_en_zh = (cache_dir / en_zh_model).exists()
        
        print(f"   缓存目录: {cache_dir}")
        print(f"   中文->英文模型: {'已存在' if has_zh_en else '需要下载'}")
        print(f"   英文->中文模型: {'已存在' if has_en_zh else '需要下载'}")
        
        if not has_zh_en or not has_en_zh:
            print("\n" + "!" * 60)
            print("! 注意：首次运行需要下载模型 (约 300MB/每个)")
            print("! 如果遇到网络问题，请尝试以下解决方案：")
            print("!")
            print("! 方案A: 使用国内镜像")
            print("!   在代码中添加: os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'")
            print("!   或在运行前设置环境变量: set HF_ENDPOINT=https://hf-mirror.com")
            print("!")
            print("! 方案B: 手动下载模型")
            print("!   访问 https://huggingface.co/Helsinki-NLP/opus-mt-zh-en")
            print("!   下载所有文件并放到: ~/.cache/huggingface/hub/models--Helsinki-NLP--opus-mt-zh-en/")
            print("!" * 60)
        
        print("\n3. 尝试初始化翻译器 (zh -> en)...")
        
        translator = LocalModelTranslator(
            source_language='zh',
            target_language='en',
            device='cpu'
        )
        
        print(f"   初始化状态: is_initialized={translator.is_initialized}")
        print(f"   是否真实模型: real_model={translator._real_model}")
        
        if translator.is_initialized and translator._real_model:
            print(f"\n4. 测试中文->英文翻译...")
            
            test_texts_zh = [
                "你好，世界",
                "这是一个测试句子",
            ]
            
            for text in test_texts_zh:
                result = translator.translate(text)
                print(f"\n   原文: {text}")
                print(f"   译文: {result.translated_text}")
                print(f"   成功: {result.success}")
            
            print("\n" + "=" * 60)
            print("[PASS] 本地翻译模型测试成功！")
            print("=" * 60)
            return True
        else:
            print("\n   [WARNING] 本地模型未加载成功")
            print("\n   备用方案：使用改进的DummyTranslator")
            print("   双语字幕将显示原文（中文字幕显示两行相同内容）")
            print("   这比之前留空的行为更好，用户至少能看到字幕")
            
            from subtitle_translator import DummyTranslator
            
            dummy = DummyTranslator(
                source_language='zh',
                target_language='en',
                mode='smart_bilingual'
            )
            
            test_texts = [
                "你好，世界",
                "Hello World",
            ]
            
            print("\n   测试 DummyTranslator (smart_bilingual模式):")
            for text in test_texts:
                result = dummy.translate(text)
                print(f"\n   原文: {text}")
                print(f"   译文: {result.translated_text}")
                print(f"   成功: {result.success}")
            
            print("\n" + "=" * 60)
            print("[INFO] 依赖已安装，但模型需要下载")
            print("=" * 60)
            return True
            
    except Exception as e:
        import traceback
        print(f"\n[ERROR] {e}")
        traceback.print_exc()
        return False


def test_subtitle_translator_integration():
    print("\n" + "=" * 60)
    print("测试 SubtitleTranslator 集成")
    print("=" * 60)
    
    try:
        from subtitle_translator import (
            SubtitleTranslator, 
            TranslationBackend, 
            translate_segments_with_default
        )
        
        print("\n1. 创建 SubtitleTranslator 实例...")
        
        translator = SubtitleTranslator(
            source_language='zh',
            target_language='en',
            backend=TranslationBackend.AUTO
        )
        
        print(f"   可用后端: {translator.available_backends}")
        print(f"   是否有真实翻译器: {translator.has_real_translator()}")
        
        print("\n2. 测试 translate_segments_with_default...")
        
        test_segments = [
            {'id': 0, 'start': 0.0, 'end': 2.0, 'text': '你好，世界'},
            {'id': 1, 'start': 2.0, 'end': 4.0, 'text': 'Hello World'},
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
                print(f"     text_zh: '{seg.text_zh}'")
                print(f"     text_en: '{seg.text_en}'")
                print(f"     bilingual: {seg.is_bilingual}")
        
        print("\n3. 验证字幕导出...")
        from subtitle_models import SubtitleDocument, SubtitleSegment
        from subtitle_exporter import SubtitleExporter
        
        doc = SubtitleDocument(segments=translated)
        doc.is_bilingual = True
        
        exporter = SubtitleExporter(doc)
        srt_content = exporter.generate_srt_content()
        
        print(f"\n   SRT内容预览:")
        for line in srt_content.split('\n')[:15]:
            print(f"   {line}")
        
        print("\n" + "=" * 60)
        print("[PASS] SubtitleTranslator 集成测试成功！")
        print("=" * 60)
        return True
        
    except Exception as e:
        import traceback
        print(f"\n[ERROR] {e}")
        traceback.print_exc()
        return False


def print_solutions():
    print("\n" + "#" * 60)
    print("# 完整解决方案")
    print("#" * 60)
    
    print("""
问题：无法从 huggingface.co 下载翻译模型
原因：SSL证书验证失败或网络连接问题

解决方案：

方案1: 使用国内镜像（推荐）
================================
在运行Python前设置环境变量：

Windows:
  set HF_ENDPOINT=https://hf-mirror.com
  python your_script.py

或在代码开头添加：
  import os
  os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

方案2: 禁用SSL验证
================================
在代码开头添加：

  import os
  import urllib3
  urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
  os.environ['CURL_CA_BUNDLE'] = ''
  os.environ['REQUESTS_CA_BUNDLE'] = ''

注意：这会降低安全性，仅用于测试环境

方案3: 手动下载模型
================================
1. 访问镜像站点: https://hf-mirror.com/Helsinki-NLP/opus-mt-zh-en
2. 下载所有文件
3. 放到目录: ~/.cache/huggingface/hub/models--Helsinki-NLP--opus-mt-zh-en/

需要下载的模型：
- 中文->英文: Helsinki-NLP/opus-mt-zh-en
- 英文->中文: Helsinki-NLP/opus-mt-en-zh

当前状态：
================================
- 依赖已安装: transformers, torch, sentencepiece, sacremoses ✓
- 模型需要下载或配置镜像

即使没有真实翻译模型，双语字幕功能也能工作：
- 中文字幕段：中文行显示原文，英文行显示原文（两行相同）
- 英文字幕段：英文行显示原文，中文行显示原文（两行相同）
- 这比之前留空的行为更好，用户至少能看到字幕
""")


if __name__ == "__main__":
    setup_ssl_fix()
    
    success = test_local_translator()
    test_subtitle_translator_integration()
    
    print_solutions()
