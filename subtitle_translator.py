"""
字幕翻译模块
支持双语字幕生成，提供多种翻译后端
"""

import logging
from typing import List, Dict, Any, Optional, Tuple, Callable
from dataclasses import dataclass
from enum import Enum
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class TranslationBackend(Enum):
    """翻译后端枚举"""
    AUTO = "auto"
    WHISPER_TRANSLATE = "whisper_translate"
    ONLINE_API = "online_api"
    LOCAL_MODEL = "local_model"
    DUMMY = "dummy"


@dataclass
class TranslationResult:
    """翻译结果数据类"""
    original_text: str
    translated_text: str
    source_language: str
    target_language: str
    confidence: float = 1.0
    backend: str = ""
    success: bool = True
    error_message: Optional[str] = None


class BaseTranslator(ABC):
    """翻译器基类"""
    
    backend: TranslationBackend = TranslationBackend.DUMMY
    
    def __init__(self, source_language: str = "auto", target_language: str = "en"):
        self.source_language = source_language
        self.target_language = target_language
        self._initialized = False
    
    @abstractmethod
    def translate(self, text: str) -> TranslationResult:
        """翻译单个文本"""
        pass
    
    def translate_batch(self, texts: List[str]) -> List[TranslationResult]:
        """批量翻译"""
        return [self.translate(text) for text in texts]
    
    @property
    def is_initialized(self) -> bool:
        return self._initialized


class WhisperTranslator(BaseTranslator):
    """
    使用Whisper的翻译功能
    Whisper本身支持将语音转录并翻译为英文
    """
    
    def __init__(
        self,
        source_language: str = "auto",
        target_language: str = "en",
        whisper_model=None,
    ):
        super().__init__(source_language, target_language)
        self.whisper_model = whisper_model
        self._initialized = True
    
    def translate(self, text: str) -> TranslationResult:
        """
        注意：WhisperTranslator主要用于在语音识别阶段直接翻译
        这个方法作为备用，仅返回原文本（因为Whisper不能翻译纯文本）
        """
        logger.warning("WhisperTranslator不能翻译纯文本，建议在语音识别阶段使用task='translate'")
        return TranslationResult(
            original_text=text,
            translated_text=text,
            source_language=self.source_language,
            target_language=self.target_language,
            confidence=0.5,
            backend="whisper_translate",
            success=True,
        )


class OnlineAPITranslator(BaseTranslator):
    """
    在线API翻译器
    支持多种翻译API（百度、谷歌、DeepL等）
    """
    
    SUPPORTED_APIS = ["baidu", "google", "deepl", "youdao"]
    
    def __init__(
        self,
        source_language: str = "auto",
        target_language: str = "en",
        api_type: str = "baidu",
        api_key: Optional[str] = None,
        app_id: Optional[str] = None,
    ):
        super().__init__(source_language, target_language)
        self.api_type = api_type.lower()
        self.api_key = api_key
        self.app_id = app_id
        self._initialized = self._check_credentials()
    
    def _check_credentials(self) -> bool:
        if self.api_type == "baidu":
            return self.api_key is not None and self.app_id is not None
        elif self.api_type in ["google", "deepl", "youdao"]:
            return self.api_key is not None
        return False
    
    def translate(self, text: str) -> TranslationResult:
        if not self._initialized:
            return TranslationResult(
                original_text=text,
                translated_text=text,
                source_language=self.source_language,
                target_language=self.target_language,
                confidence=0.0,
                backend=f"online_{self.api_type}",
                success=False,
                error_message=f"API凭证未配置: {self.api_type}",
            )
        
        try:
            if self.api_type == "baidu":
                return self._translate_baidu(text)
            elif self.api_type == "google":
                return self._translate_google(text)
            elif self.api_type == "deepl":
                return self._translate_deepl(text)
            elif self.api_type == "youdao":
                return self._translate_youdao(text)
        except Exception as e:
            logger.error(f"在线翻译失败: {e}")
            return TranslationResult(
                original_text=text,
                translated_text=text,
                source_language=self.source_language,
                target_language=self.target_language,
                confidence=0.0,
                backend=f"online_{self.api_type}",
                success=False,
                error_message=str(e),
            )
        
        return TranslationResult(
            original_text=text,
            translated_text=text,
            source_language=self.source_language,
            target_language=self.target_language,
            confidence=0.0,
            backend=f"online_{self.api_type}",
            success=False,
            error_message="不支持的API类型",
        )
    
    def _translate_baidu(self, text: str) -> TranslationResult:
        try:
            import requests
            import hashlib
            import uuid
            import time
            
            url = "https://fanyi-api.baidu.com/api/trans/vip/translate"
            
            salt = str(uuid.uuid4())
            sign_str = f"{self.app_id}{text}{salt}{self.api_key}"
            sign = hashlib.md5(sign_str.encode()).hexdigest()
            
            from_lang = self._map_language_baidu(self.source_language)
            to_lang = self._map_language_baidu(self.target_language)
            
            params = {
                'q': text,
                'from': from_lang,
                'to': to_lang,
                'appid': self.app_id,
                'salt': salt,
                'sign': sign,
            }
            
            response = requests.get(url, params=params, timeout=10)
            result = response.json()
            
            if 'trans_result' in result:
                translated_text = result['trans_result'][0]['dst']
                return TranslationResult(
                    original_text=text,
                    translated_text=translated_text,
                    source_language=self.source_language,
                    target_language=self.target_language,
                    confidence=0.9,
                    backend="online_baidu",
                    success=True,
                )
            else:
                error_msg = result.get('error_msg', '未知错误')
                return TranslationResult(
                    original_text=text,
                    translated_text=text,
                    source_language=self.source_language,
                    target_language=self.target_language,
                    confidence=0.0,
                    backend="online_baidu",
                    success=False,
                    error_message=error_msg,
                )
                
        except ImportError:
            return TranslationResult(
                original_text=text,
                translated_text=text,
                source_language=self.source_language,
                target_language=self.target_language,
                confidence=0.0,
                backend="online_baidu",
                success=False,
                error_message="requests库未安装，请运行: pip install requests",
            )
    
    def _translate_google(self, text: str) -> TranslationResult:
        try:
            from googletrans import Translator
            
            translator = Translator()
            src_lang = self._map_language_google(self.source_language)
            dest_lang = self._map_language_google(self.target_language)
            
            result = translator.translate(text, src=src_lang, dest=dest_lang)
            
            return TranslationResult(
                original_text=text,
                translated_text=result.text,
                source_language=self.source_language,
                target_language=self.target_language,
                confidence=0.85,
                backend="online_google",
                success=True,
            )
        except ImportError:
            return TranslationResult(
                original_text=text,
                translated_text=text,
                source_language=self.source_language,
                target_language=self.target_language,
                confidence=0.0,
                backend="online_google",
                success=False,
                error_message="googletrans库未安装，请运行: pip install googletrans==4.0.0-rc1",
            )
        except Exception as e:
            return TranslationResult(
                original_text=text,
                translated_text=text,
                source_language=self.source_language,
                target_language=self.target_language,
                confidence=0.0,
                backend="online_google",
                success=False,
                error_message=str(e),
            )
    
    def _translate_deepl(self, text: str) -> TranslationResult:
        try:
            import requests
            
            url = "https://api-free.deepl.com/v2/translate"
            
            source_lang = self._map_language_deepl(self.source_language)
            target_lang = self._map_language_deepl(self.target_language)
            
            headers = {
                'Authorization': f'DeepL-Auth-Key {self.api_key}',
            }
            
            data = {
                'text': text,
                'target_lang': target_lang.upper(),
            }
            
            if source_lang and source_lang != 'auto':
                data['source_lang'] = source_lang.upper()
            
            response = requests.post(url, headers=headers, data=data, timeout=10)
            result = response.json()
            
            if 'translations' in result:
                translated_text = result['translations'][0]['text']
                return TranslationResult(
                    original_text=text,
                    translated_text=translated_text,
                    source_language=self.source_language,
                    target_language=self.target_language,
                    confidence=0.95,
                    backend="online_deepl",
                    success=True,
                )
            else:
                error_msg = result.get('message', '未知错误')
                return TranslationResult(
                    original_text=text,
                    translated_text=text,
                    source_language=self.source_language,
                    target_language=self.target_language,
                    confidence=0.0,
                    backend="online_deepl",
                    success=False,
                    error_message=error_msg,
                )
                
        except ImportError:
            return TranslationResult(
                original_text=text,
                translated_text=text,
                source_language=self.source_language,
                target_language=self.target_language,
                confidence=0.0,
                backend="online_deepl",
                success=False,
                error_message="requests库未安装",
            )
    
    def _translate_youdao(self, text: str) -> TranslationResult:
        return TranslationResult(
            original_text=text,
            translated_text=text,
            source_language=self.source_language,
            target_language=self.target_language,
            confidence=0.0,
            backend="online_youdao",
            success=False,
            error_message="有道翻译API暂未实现",
        )
    
    def _map_language_baidu(self, lang: str) -> str:
        lang_map = {
            'auto': 'auto',
            'zh': 'zh',
            'en': 'en',
            'ja': 'jp',
            'ko': 'kor',
            'fr': 'fra',
            'de': 'de',
            'es': 'spa',
            'ru': 'ru',
            'pt': 'pt',
            'it': 'it',
        }
        return lang_map.get(lang, 'auto')
    
    def _map_language_google(self, lang: str) -> str:
        lang_map = {
            'auto': 'auto',
            'zh': 'zh-cn',
            'en': 'en',
            'ja': 'ja',
            'ko': 'ko',
            'fr': 'fr',
            'de': 'de',
            'es': 'es',
            'ru': 'ru',
            'pt': 'pt',
            'it': 'it',
        }
        return lang_map.get(lang, 'auto')
    
    def _map_language_deepl(self, lang: str) -> str:
        lang_map = {
            'auto': '',
            'zh': 'zh',
            'en': 'en',
            'ja': 'ja',
            'ko': 'ko',
            'fr': 'fr',
            'de': 'de',
            'es': 'es',
            'ru': 'ru',
            'pt': 'pt',
            'it': 'it',
        }
        return lang_map.get(lang, '')


class LocalModelTranslator(BaseTranslator):
    """
    本地模型翻译器
    使用Helsinki-NLP的OPUS-MT模型或其他本地翻译模型
    """
    
    def __init__(
        self,
        source_language: str = "zh",
        target_language: str = "en",
        model_name: Optional[str] = None,
        device: str = "cpu",
    ):
        super().__init__(source_language, target_language)
        self.model_name = model_name or self._get_default_model_name(source_language, target_language)
        self.device = device
        self.model = None
        self.tokenizer = None
        self._initialized = False
        self._load_model()
    
    def _get_default_model_name(self, source: str, target: str) -> str:
        model_map = {
            ('zh', 'en'): "Helsinki-NLP/opus-mt-zh-en",
            ('en', 'zh'): "Helsinki-NLP/opus-mt-en-zh",
            ('ja', 'en'): "Helsinki-NLP/opus-mt-ja-en",
            ('ko', 'en'): "Helsinki-NLP/opus-mt-ko-en",
        }
        return model_map.get((source, target), "Helsinki-NLP/opus-mt-zh-en")
    
    def _load_model(self):
        try:
            from transformers import MarianMTModel, MarianTokenizer
            
            logger.info(f"正在加载本地翻译模型: {self.model_name}")
            
            self.tokenizer = MarianTokenizer.from_pretrained(self.model_name)
            self.model = MarianMTModel.from_pretrained(self.model_name)
            self.model = self.model.to(self.device)
            
            self._initialized = True
            logger.info(f"本地翻译模型加载成功: {self.model_name}")
            
        except ImportError as e:
            logger.warning(f"无法加载本地翻译模型: {e}")
            logger.warning("请安装: pip install transformers sentencepiece torch")
            self._initialized = False
        except Exception as e:
            logger.error(f"加载本地翻译模型失败: {e}")
            self._initialized = False
    
    def translate(self, text: str) -> TranslationResult:
        if not self._initialized:
            return TranslationResult(
                original_text=text,
                translated_text=text,
                source_language=self.source_language,
                target_language=self.target_language,
                confidence=0.0,
                backend="local_model",
                success=False,
                error_message="本地模型未初始化",
            )
        
        try:
            import torch
            
            with torch.no_grad():
                inputs = self.tokenizer(text, return_tensors="pt", padding=True)
                inputs = {k: v.to(self.device) for k, v in inputs.items()}
                
                outputs = self.model.generate(**inputs)
                translated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            return TranslationResult(
                original_text=text,
                translated_text=translated_text,
                source_language=self.source_language,
                target_language=self.target_language,
                confidence=0.8,
                backend="local_model",
                success=True,
            )
            
        except Exception as e:
            logger.error(f"本地翻译失败: {e}")
            return TranslationResult(
                original_text=text,
                translated_text=text,
                source_language=self.source_language,
                target_language=self.target_language,
                confidence=0.0,
                backend="local_model",
                success=False,
                error_message=str(e),
            )


class DummyTranslator(BaseTranslator):
    """
    模拟翻译器
    用于测试或当没有可用翻译后端时，简单返回原文本
    """
    
    def __init__(
        self,
        source_language: str = "auto",
        target_language: str = "en",
        mode: str = "same_text",
    ):
        super().__init__(source_language, target_language)
        self.mode = mode
        self._initialized = True
    
    def translate(self, text: str) -> TranslationResult:
        if self.mode == "same_text":
            translated = text
        elif self.mode == "prefix":
            translated = f"[{self.target_language}] {text}"
        elif self.mode == "empty":
            translated = ""
        else:
            translated = text
        
        return TranslationResult(
            original_text=text,
            translated_text=translated,
            source_language=self.source_language,
            target_language=self.target_language,
            confidence=0.1,
            backend="dummy",
            success=True,
        )


class SubtitleTranslator:
    """
    字幕翻译管理器
    统一管理多种翻译后端，提供字幕级别的翻译服务
    """
    
    def __init__(
        self,
        source_language: str = "auto",
        target_language: str = "en",
        backend: TranslationBackend = TranslationBackend.AUTO,
        whisper_model=None,
        api_type: Optional[str] = None,
        api_key: Optional[str] = None,
        app_id: Optional[str] = None,
        local_model_name: Optional[str] = None,
        device: str = "cpu",
    ):
        self.source_language = source_language
        self.target_language = target_language
        self.backend = backend
        
        self.translators: Dict[str, BaseTranslator] = {}
        self._default_translator: Optional[BaseTranslator] = None
        
        self._initialize_translators(
            whisper_model=whisper_model,
            api_type=api_type,
            api_key=api_key,
            app_id=app_id,
            local_model_name=local_model_name,
            device=device,
        )
    
    def _initialize_translators(
        self,
        whisper_model=None,
        api_type: Optional[str] = None,
        api_key: Optional[str] = None,
        app_id: Optional[str] = None,
        local_model_name: Optional[str] = None,
        device: str = "cpu",
    ):
        if whisper_model is not None:
            self.translators['whisper'] = WhisperTranslator(
                source_language=self.source_language,
                target_language=self.target_language,
                whisper_model=whisper_model,
            )
        
        if api_type and api_key:
            try:
                self.translators['online'] = OnlineAPITranslator(
                    source_language=self.source_language,
                    target_language=self.target_language,
                    api_type=api_type,
                    api_key=api_key,
                    app_id=app_id,
                )
            except Exception as e:
                logger.warning(f"在线翻译API初始化失败: {e}")
        
        if local_model_name or self.backend == TranslationBackend.LOCAL_MODEL:
            try:
                self.translators['local'] = LocalModelTranslator(
                    source_language=self.source_language,
                    target_language=self.target_language,
                    model_name=local_model_name,
                    device=device,
                )
            except Exception as e:
                logger.warning(f"本地翻译模型初始化失败: {e}")
        
        self.translators['dummy'] = DummyTranslator(
            source_language=self.source_language,
            target_language=self.target_language,
        )
        
        self._select_default_translator()
    
    def _select_default_translator(self):
        priority = ['local', 'online', 'whisper', 'dummy']
        
        for key in priority:
            if key in self.translators and self.translators[key].is_initialized:
                self._default_translator = self.translators[key]
                logger.info(f"选择翻译后端: {key}")
                return
        
        self._default_translator = self.translators.get('dummy')
    
    def translate_text(
        self,
        text: str,
        backend: Optional[str] = None,
    ) -> TranslationResult:
        translator = self._get_translator(backend)
        return translator.translate(text)
    
    def translate_batch(
        self,
        texts: List[str],
        backend: Optional[str] = None,
    ) -> List[TranslationResult]:
        translator = self._get_translator(backend)
        return translator.translate_batch(texts)
    
    def _get_translator(self, backend: Optional[str] = None) -> BaseTranslator:
        if backend and backend in self.translators:
            return self.translators[backend]
        return self._default_translator or self.translators['dummy']
    
    def translate_segments(
        self,
        segments: List[Any],
        source_language: str = "zh",
        target_language: str = "en",
        bilingual_order: str = "zh_en",
        backend: Optional[str] = None,
    ) -> List[Any]:
        from subtitle_models import SubtitleSegment
        
        results = []
        
        for seg in segments:
            if isinstance(seg, dict):
                segment = SubtitleSegment.from_dict(seg)
            else:
                segment = seg
            
            original_text = segment.text
            
            translation = self.translate_text(original_text, backend)
            
            if source_language == "zh" and target_language == "en":
                segment.text_zh = original_text
                segment.text_en = translation.translated_text
            elif source_language == "en" and target_language == "zh":
                segment.text_en = original_text
                segment.text_zh = translation.translated_text
            else:
                if self.target_language == "en":
                    segment.text_en = translation.translated_text
                    segment.text_zh = original_text
                else:
                    segment.text_zh = translation.translated_text
                    segment.text_en = original_text
            
            segment.is_bilingual = True
            segment.bilingual_order = bilingual_order
            
            results.append(segment)
        
        return results
    
    def translate_document(
        self,
        document: Any,
        source_language: Optional[str] = None,
        target_language: Optional[str] = None,
        bilingual_order: str = "zh_en",
        backend: Optional[str] = None,
    ) -> Any:
        from subtitle_models import SubtitleDocument
        
        if source_language is None:
            source_language = document.original_language or self.source_language
        if target_language is None:
            target_language = self.target_language
        
        translated_segments = self.translate_segments(
            document.segments,
            source_language=source_language,
            target_language=target_language,
            bilingual_order=bilingual_order,
            backend=backend,
        )
        
        new_document = SubtitleDocument(
            segments=translated_segments,
            styles=document.styles,
            title=document.title,
            original_language=source_language,
            translated_language=target_language,
            is_bilingual=True,
            metadata={
                **document.metadata,
                'translation_backend': self._default_translator.__class__.__name__ if self._default_translator else 'unknown',
            },
        )
        
        return new_document
    
    @property
    def available_backends(self) -> List[str]:
        return [key for key, translator in self.translators.items() if translator.is_initialized]
    
    def is_available(self) -> bool:
        """检查是否有可用的翻译后端"""
        return len(self.available_backends) > 0
    
    @property
    def preferred_backend(self) -> TranslationBackend:
        """获取首选翻译后端"""
        if self._default_translator:
            return self._default_translator.backend
        return TranslationBackend.DUMMY


_default_translator: Optional[SubtitleTranslator] = None


def get_translator(
    source_language: str = "zh",
    target_language: str = "en",
) -> SubtitleTranslator:
    """
    获取全局翻译器实例（单例模式）
    
    Args:
        source_language: 源语言代码
        target_language: 目标语言代码
    
    Returns:
        SubtitleTranslator实例
    """
    global _default_translator
    
    if _default_translator is None:
        _default_translator = SubtitleTranslator(
            source_language=source_language,
            target_language=target_language,
        )
    
    return _default_translator


def translate_segments_with_default(
    segments: List[Any],
    source_language: str = "zh",
    target_language: str = "en",
    bilingual_order: str = "zh_en",
) -> List[Any]:
    """
    使用默认翻译器翻译字幕段
    
    Args:
        segments: 字幕段列表
        source_language: 源语言
        target_language: 目标语言
        bilingual_order: 双语显示顺序
    
    Returns:
        翻译后的字幕段列表
    """
    translator = get_translator(source_language, target_language)
    return translator.translate_segments(
        segments=segments,
        source_language=source_language,
        target_language=target_language,
        bilingual_order=bilingual_order,
    )


def create_bilingual_document(
    segments: List[Dict[str, Any]],
    source_language: str = "zh",
    target_language: str = "en",
    bilingual_order: str = "zh_en",
    translator: Optional[SubtitleTranslator] = None,
) -> Any:
    """
    创建双语文档
    
    Args:
        segments: 原始字幕段列表
        source_language: 源语言
        target_language: 目标语言
        bilingual_order: 双语显示顺序
        translator: 可选的翻译器实例
    
    Returns:
        双语字幕文档
    """
    from subtitle_models import (
        SubtitleDocument, SubtitleSegment,
        create_document_from_segments
    )
    
    if translator is None:
        translator = get_translator(source_language, target_language)
    
    doc = create_document_from_segments(segments, is_bilingual=False)
    
    translated_doc = translator.translate_document(
        document=doc,
        source_language=source_language,
        target_language=target_language,
        bilingual_order=bilingual_order,
    )
    
    return translated_doc
