"""
字幕翻译模块
支持多种翻译后端，实现双语字幕生成
"""

import logging
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import re

logger = logging.getLogger(__name__)


class TranslationBackend(Enum):
    """翻译后端枚举"""
    AUTO = "auto"
    WHISPER = "whisper"
    ONLINE = "online"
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


def is_chinese_text(text: str) -> bool:
    """检查文本是否主要是中文"""
    if not text:
        return False
    
    chinese_count = 0
    for char in text:
        if '\u4e00' <= char <= '\u9fff':
            chinese_count += 1
    
    if len(text) == 0:
        return False
    
    return chinese_count / len(text) > 0.3


def is_english_text(text: str) -> bool:
    """检查文本是否主要是英文"""
    if not text:
        return False
    
    text = re.sub(r'[0-9\s!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~]', '', text)
    
    if len(text) == 0:
        return False
    
    english_count = 0
    for char in text:
        if ('a' <= char <= 'z') or ('A' <= char <= 'Z'):
            english_count += 1
    
    return english_count / len(text) > 0.6


def detect_text_language(text: str) -> Tuple[str, float]:
    """
    检测文本的语言
    
    Returns:
        (language_code, confidence)
    """
    if not text or not text.strip():
        return 'unknown', 0.0
    
    if is_chinese_text(text):
        return 'zh', 0.95
    elif is_english_text(text):
        return 'en', 0.95
    
    return 'unknown', 0.5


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
    
    def __init__(
        self,
        source_language: str = "auto",
        target_language: str = "en",
        api_type: str = "baidu",
        api_key: Optional[str] = None,
        app_id: Optional[str] = None,
    ):
        super().__init__(source_language, target_language)
        self.api_type = api_type
        self.api_key = api_key
        self.app_id = app_id
        self._initialized = False
        
        self._try_initialize()
    
    def _try_initialize(self):
        """尝试初始化API翻译器"""
        try:
            if self.api_type == "baidu":
                if self.api_key and self.app_id:
                    self._initialized = True
                    logger.info(f"百度翻译API初始化完成")
                else:
                    logger.warning("百度翻译需要 app_id 和 api_key")
            elif self.api_type == "google":
                self._initialized = True
                logger.info("谷歌翻译（无密钥模式）初始化完成")
            elif self.api_type == "deepl":
                if self.api_key:
                    self._initialized = True
                    logger.info("DeepL翻译API初始化完成")
                else:
                    logger.warning("DeepL翻译需要 api_key")
            elif self.api_type == "youdao":
                if self.api_key and self.app_id:
                    self._initialized = True
                    logger.info("有道翻译API初始化完成")
                else:
                    logger.warning("有道翻译需要 app_id 和 api_key")
        except Exception as e:
            logger.warning(f"在线API翻译器初始化失败: {e}")
    
    def translate(self, text: str) -> TranslationResult:
        """
        使用在线API翻译
        """
        if not self._initialized:
            return TranslationResult(
                original_text=text,
                translated_text=text,
                source_language=self.source_language,
                target_language=self.target_language,
                confidence=0.0,
                backend=f"online_{self.api_type}",
                success=False,
                error_message="API未正确初始化",
            )
        
        source_lang, _ = detect_text_language(text)
        
        actual_source = self.source_language if self.source_language != 'auto' else source_lang
        actual_target = self.target_language
        
        logger.info(f"使用 {self.api_type} API翻译: {text[:50]}... ({actual_source} -> {actual_target})")
        
        try:
            if self.api_type == "baidu":
                translated_text = self._baidu_translate(text, actual_source, actual_target)
            elif self.api_type == "google":
                translated_text = self._google_translate(text, actual_source, actual_target)
            else:
                translated_text = self._mock_translate(text, actual_source, actual_target)
            
            return TranslationResult(
                original_text=text,
                translated_text=translated_text,
                source_language=actual_source,
                target_language=actual_target,
                confidence=0.8,
                backend=f"online_{self.api_type}",
                success=True,
            )
        except Exception as e:
            logger.error(f"API翻译失败: {e}")
            return TranslationResult(
                original_text=text,
                translated_text=text,
                source_language=actual_source,
                target_language=actual_target,
                confidence=0.0,
                backend=f"online_{self.api_type}",
                success=False,
                error_message=str(e),
            )
    
    def _baidu_translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """
        真实的百度翻译API调用
        文档: https://fanyi-api.baidu.com/doc/21
        """
        import hashlib
        import uuid
        import urllib.request
        import urllib.parse
        import json
        
        if not self.app_id or not self.api_key:
            logger.warning("百度翻译API未配置，使用备用模式")
            return self._mock_translate(text, source_lang, target_lang)
        
        api_url = "https://fanyi-api.baidu.com/api/trans/vip/translate"
        
        from_lang = self._map_baidu_lang_code(source_lang)
        to_lang = self._map_baidu_lang_code(target_lang)
        
        salt = str(uuid.uuid4()).replace('-', '')
        
        sign_str = f"{self.app_id}{text}{salt}{self.api_key}"
        sign = hashlib.md5(sign_str.encode('utf-8')).hexdigest()
        
        params = {
            'q': text,
            'from': from_lang,
            'to': to_lang,
            'appid': self.app_id,
            'salt': salt,
            'sign': sign
        }
        
        url = f"{api_url}?{urllib.parse.urlencode(params)}"
        
        logger.info(f"百度翻译请求: {from_lang} -> {to_lang}")
        
        try:
            req = urllib.request.Request(url)
            with urllib.request.urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode('utf-8'))
            
            if 'error_code' in result:
                logger.error(f"百度翻译API错误: {result['error_code']} - {result.get('error_msg', 'Unknown')}")
                return self._mock_translate(text, source_lang, target_lang)
            
            if 'trans_result' in result and len(result['trans_result']) > 0:
                translated_parts = [item.get('dst', text) for item in result['trans_result']]
                translated_text = '\n'.join(translated_parts)
                logger.info(f"翻译成功: {text[:30]}... -> {translated_text[:30]}...")
                return translated_text
            
            return text
            
        except Exception as e:
            logger.error(f"百度翻译请求失败: {e}")
            return self._mock_translate(text, source_lang, target_lang)
    
    def _map_baidu_lang_code(self, lang: str) -> str:
        """映射语言代码到百度翻译API的代码"""
        lang_map = {
            'zh': 'zh',
            'zh-cn': 'zh',
            'en': 'en',
            'ja': 'jp',
            'jp': 'jp',
            'ko': 'kor',
            'kor': 'kor',
            'fr': 'fra',
            'fra': 'fra',
            'de': 'de',
            'es': 'spa',
            'spa': 'spa',
            'ru': 'ru',
            'pt': 'pt',
            'it': 'it',
            'auto': 'auto'
        }
        return lang_map.get(lang.lower(), 'auto')
    
    def _google_translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """
        简单的谷歌翻译（无密钥模式）
        注意：这是一个备用方案，可能不稳定
        """
        try:
            import urllib.request
            import urllib.parse
            import json
            
            from_lang = source_lang if source_lang != 'auto' else 'auto'
            to_lang = target_lang
            
            url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl={from_lang}&tl={to_lang}&dt=t&q={urllib.parse.quote(text)}"
            
            req = urllib.request.Request(url)
            req.add_header('User-Agent', 'Mozilla/5.0')
            
            with urllib.request.urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode('utf-8'))
            
            if result and len(result) > 0 and result[0]:
                translated_parts = [item[0] for item in result[0] if item and item[0]]
                translated_text = ''.join(translated_parts)
                logger.info(f"Google翻译成功: {text[:30]}... -> {translated_text[:30]}...")
                return translated_text
            
            return text
        except Exception as e:
            logger.error(f"Google翻译失败: {e}")
            return self._mock_translate(text, source_lang, target_lang)
    
    def _mock_translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """模拟翻译（备用方案）"""
        logger.warning(f"使用备用翻译模式，建议配置真实的翻译API")
        
        if source_lang == 'zh' and target_lang == 'en':
            return text
        elif source_lang == 'en' and target_lang == 'zh':
            return text
        return text


class LocalModelTranslator(BaseTranslator):
    """
    本地模型翻译器
    使用Helsinki-NLP的OPUS-MT模型或其他本地翻译模型
    """
    
    MODEL_MAPPING = {
        ('zh', 'en'): 'Helsinki-NLP/opus-mt-zh-en',
        ('en', 'zh'): 'Helsinki-NLP/opus-mt-en-zh',
        ('ja', 'en'): 'Helsinki-NLP/opus-mt-ja-en',
        ('en', 'ja'): 'Helsinki-NLP/opus-mt-en-ja',
        ('ko', 'en'): 'Helsinki-NLP/opus-mt-ko-en',
        ('en', 'ko'): 'Helsinki-NLP/opus-mt-en-ko',
        ('fr', 'en'): 'Helsinki-NLP/opus-mt-fr-en',
        ('en', 'fr'): 'Helsinki-NLP/opus-mt-en-fr',
        ('de', 'en'): 'Helsinki-NLP/opus-mt-de-en',
        ('en', 'de'): 'Helsinki-NLP/opus-mt-en-de',
    }
    
    _loaded_models: Dict[str, Any] = {}
    
    def __init__(
        self,
        source_language: str = "zh",
        target_language: str = "en",
        model_name: Optional[str] = None,
        device: str = "cpu",
    ):
        super().__init__(source_language, target_language)
        self.model_name = model_name
        self.device = device
        self._model = None
        self._tokenizer = None
        self._initialized = False
        self._real_model = False
        
        self._try_initialize()
    
    def _try_initialize(self):
        """尝试加载本地翻译模型"""
        try:
            logger.info("尝试加载本地翻译模型...")
            
            import importlib.util
            
            transformers_available = importlib.util.find_spec("transformers") is not None
            torch_available = importlib.util.find_spec("torch") is not None
            
            if not transformers_available or not torch_available:
                logger.warning("未安装 transformers 或 torch，无法使用本地翻译模型")
                logger.warning("如需本地翻译模型，请运行: pip install transformers torch sentencepiece sacremoses")
                self._initialized = False
                self._real_model = False
                return
            
            if self.model_name:
                model_key = self.model_name
            else:
                lang_pair = (self.source_language, self.target_language)
                if lang_pair in self.MODEL_MAPPING:
                    model_key = self.MODEL_MAPPING[lang_pair]
                elif self.source_language == 'auto':
                    model_key = self.MODEL_MAPPING.get(('zh', 'en'), 'Helsinki-NLP/opus-mt-zh-en')
                else:
                    logger.warning(f"不支持的语言对: {self.source_language} -> {self.target_language}")
                    self._initialized = False
                    self._real_model = False
                    return
            
            if model_key in self._loaded_models:
                logger.info(f"使用已缓存的模型: {model_key}")
                self._tokenizer, self._model = self._loaded_models[model_key]
                self._initialized = True
                self._real_model = True
                self.model_name = model_key
                logger.info(f"本地翻译模型已加载: {model_key}")
                return
            
            logger.info(f"首次加载模型: {model_key} (这可能需要几分钟下载)")
            
            from transformers import MarianMTModel, MarianTokenizer
            
            self._tokenizer = MarianTokenizer.from_pretrained(model_key)
            self._model = MarianMTModel.from_pretrained(model_key)
            
            import torch
            if self.device == 'cuda' and torch.cuda.is_available():
                self._model = self._model.to('cuda')
                logger.info(f"模型已移至 GPU")
            else:
                logger.info(f"模型运行在 CPU 上")
            
            self._loaded_models[model_key] = (self._tokenizer, self._model)
            self._initialized = True
            self._real_model = True
            self.model_name = model_key
            
            logger.info(f"本地翻译模型加载完成: {model_key}")
                
        except Exception as e:
            logger.warning(f"本地翻译模型初始化失败: {e}")
            logger.warning("将使用备用翻译模式")
            self._initialized = False
            self._real_model = False
    
    def translate(self, text: str) -> TranslationResult:
        """使用本地模型翻译"""
        detected_lang, confidence = detect_text_language(text)
        
        actual_source = self.source_language if self.source_language != 'auto' else detected_lang
        
        if not self._real_model:
            return TranslationResult(
                original_text=text,
                translated_text="",
                source_language=actual_source,
                target_language=self.target_language,
                confidence=0.0,
                backend="local_model",
                success=False,
                error_message="本地模型未加载，翻译功能不可用",
            )
        
        try:
            import torch
            
            max_length = 512
            inputs = self._tokenizer(
                text,
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=max_length
            )
            
            if self.device == 'cuda' and torch.cuda.is_available():
                inputs = {k: v.to('cuda') for k, v in inputs.items()}
            
            with torch.no_grad():
                outputs = self._model.generate(
                    **inputs,
                    max_length=max_length,
                    num_beams=4,
                    early_stopping=True
                )
            
            translated = self._tokenizer.decode(outputs[0], skip_special_tokens=True)
            
            logger.info(f"[本地翻译] {actual_source}->{self.target_language}: {text[:50]}... -> {translated[:50]}...")
            
            return TranslationResult(
                original_text=text,
                translated_text=translated,
                source_language=actual_source,
                target_language=self.target_language,
                confidence=0.9,
                backend=f"local_{self.model_name}",
                success=True,
            )
            
        except Exception as e:
            logger.error(f"翻译出错: {e}")
            return TranslationResult(
                original_text=text,
                translated_text="",
                source_language=actual_source,
                target_language=self.target_language,
                confidence=0.0,
                backend=f"local_{self.model_name}",
                success=False,
                error_message=str(e),
            )
    
    def translate_batch(self, texts: List[str]) -> List[TranslationResult]:
        """批量翻译（更高效）"""
        if not self._real_model:
            return [self.translate(text) for text in texts]
        
        try:
            import torch
            
            results = []
            batch_size = 8
            
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                
                inputs = self._tokenizer(
                    batch,
                    return_tensors="pt",
                    padding=True,
                    truncation=True,
                    max_length=512
                )
                
                if self.device == 'cuda' and torch.cuda.is_available():
                    inputs = {k: v.to('cuda') for k, v in inputs.items()}
                
                with torch.no_grad():
                    outputs = self._model.generate(
                        **inputs,
                        max_length=512,
                        num_beams=4,
                        early_stopping=True
                    )
                
                for j, output in enumerate(outputs):
                    translated = self._tokenizer.decode(output, skip_special_tokens=True)
                    source_lang, _ = detect_text_language(batch[j])
                    
                    results.append(TranslationResult(
                        original_text=batch[j],
                        translated_text=translated,
                        source_language=source_lang,
                        target_language=self.target_language,
                        confidence=0.9,
                        backend=f"local_{self.model_name}",
                        success=True,
                    ))
            
            return results
            
        except Exception as e:
            logger.error(f"批量翻译出错: {e}")
            return [self.translate(text) for text in texts]


class DummyTranslator(BaseTranslator):
    """
    模拟翻译器
    用于测试或当没有可用翻译后端时
    支持智能双语模式：根据文本语言自动分配中英文字幕
    """
    
    def __init__(
        self,
        source_language: str = "auto",
        target_language: str = "en",
        mode: str = "smart_bilingual",
    ):
        """
        Args:
            mode: 
                - "smart_bilingual": 智能双语模式，自动检测语言并分配
                - "same_text": 返回相同文本
                - "prefix": 添加语言前缀
                - "empty": 返回空字符串
        """
        super().__init__(source_language, target_language)
        self.mode = mode
        self._initialized = True
    
    def translate(self, text: str) -> TranslationResult:
        """
        智能翻译处理
        根据源语言和目标语言自动处理
        """
        detected_lang, confidence = detect_text_language(text)
        
        if self.mode == "smart_bilingual":
            if self.source_language == 'zh' and self.target_language == 'en':
                if detected_lang == 'zh':
                    return TranslationResult(
                        original_text=text,
                        translated_text=text,
                        source_language='zh',
                        target_language='en',
                        confidence=confidence,
                        backend="dummy_smart",
                        success=True,
                        error_message="翻译后端不可用，使用原文作为双语显示",
                    )
                elif detected_lang == 'en':
                    return TranslationResult(
                        original_text=text,
                        translated_text=text,
                        source_language='en',
                        target_language='zh',
                        confidence=confidence,
                        backend="dummy_smart",
                        success=True,
                    )
            
            elif self.source_language == 'en' and self.target_language == 'zh':
                if detected_lang == 'en':
                    return TranslationResult(
                        original_text=text,
                        translated_text=text,
                        source_language='en',
                        target_language='zh',
                        confidence=confidence,
                        backend="dummy_smart",
                        success=True,
                        error_message="翻译后端不可用，使用原文作为双语显示",
                    )
                elif detected_lang == 'zh':
                    return TranslationResult(
                        original_text=text,
                        translated_text=text,
                        source_language='zh',
                        target_language='en',
                        confidence=confidence,
                        backend="dummy_smart",
                        success=True,
                    )
            
            return TranslationResult(
                original_text=text,
                translated_text=text,
                source_language=detected_lang,
                target_language=self.target_language,
                confidence=confidence,
                backend="dummy_smart",
                success=True,
            )
        
        elif self.mode == "same_text":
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
        """初始化所有可用的翻译后端"""
        
        if whisper_model is not None:
            try:
                self.translators['whisper'] = WhisperTranslator(
                    source_language=self.source_language,
                    target_language=self.target_language,
                    whisper_model=whisper_model,
                )
                logger.info("Whisper翻译后端初始化完成")
            except Exception as e:
                logger.warning(f"Whisper翻译后端初始化失败: {e}")
        
        if api_type:
            try:
                self.translators['online'] = OnlineAPITranslator(
                    source_language=self.source_language,
                    target_language=self.target_language,
                    api_type=api_type,
                    api_key=api_key,
                    app_id=app_id,
                )
                if self.translators['online'].is_initialized:
                    logger.info(f"在线API翻译后端 ({api_type}) 初始化完成")
            except Exception as e:
                logger.warning(f"在线API翻译后端初始化失败: {e}")
        
        if local_model_name or self.backend == TranslationBackend.LOCAL_MODEL:
            try:
                self.translators['local'] = LocalModelTranslator(
                    source_language=self.source_language,
                    target_language=self.target_language,
                    model_name=local_model_name,
                    device=device,
                )
                if self.translators['local'].is_initialized:
                    logger.info("本地翻译模型后端初始化完成")
            except Exception as e:
                logger.warning(f"本地翻译模型后端初始化失败: {e}")
        
        self.translators['dummy'] = DummyTranslator(
            source_language=self.source_language,
            target_language=self.target_language,
            mode="smart_bilingual",
        )
        
        self._select_default_translator()
    
    def _select_default_translator(self):
        """选择默认翻译后端"""
        priority = ['online', 'local', 'whisper', 'dummy']
        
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
        """
        翻译字幕段并设置双语属性
        
        智能双语逻辑：
        - 检测文本的实际语言
        - 如果是中文：text_zh = 原文，text_en = 翻译结果（中文->英文）
        - 如果是英文：text_en = 原文，text_zh = 翻译结果（英文->中文）
        - 确保真正调用翻译API获取翻译结果
        """
        from subtitle_models import SubtitleSegment
        
        results = []
        warnings_issued = False
        translation_count = 0
        success_count = 0
        
        for seg in segments:
            if isinstance(seg, dict):
                segment = SubtitleSegment.from_dict(seg)
            else:
                segment = seg
            
            original_text = segment.text.strip()
            
            if not original_text:
                segment.text_zh = ""
                segment.text_en = ""
                segment.is_bilingual = False
                results.append(segment)
                continue
            
            detected_lang, _ = detect_text_language(original_text)
            
            logger.info(f"[翻译处理] 检测到语言: {detected_lang}, 文本: {original_text[:40]}...")
            
            if detected_lang == 'zh':
                segment.text_zh = original_text
                
                translation = self.translate_text(original_text, backend)
                translation_count += 1
                
                if translation.success and translation.translated_text:
                    if translation.translated_text != original_text:
                        segment.text_en = translation.translated_text
                        success_count += 1
                        logger.info(f"[翻译成功] 中文->英文: {original_text[:30]}... -> {translation.translated_text[:30]}...")
                    else:
                        segment.text_en = original_text
                        if not warnings_issued:
                            logger.warning("翻译后端返回原文，可能是API未正确配置或调用失败。")
                            warnings_issued = True
                else:
                    segment.text_en = original_text
                    if not warnings_issued:
                        logger.warning(f"翻译失败: {translation.error_message if hasattr(translation, 'error_message') else '未知错误'}")
                        warnings_issued = True
                
                segment.is_bilingual = True
                segment.bilingual_order = bilingual_order
            
            elif detected_lang == 'en':
                segment.text_en = original_text
                
                translation = self.translate_text(original_text, backend)
                translation_count += 1
                
                if translation.success and translation.translated_text:
                    if translation.translated_text != original_text:
                        segment.text_zh = translation.translated_text
                        success_count += 1
                        logger.info(f"[翻译成功] 英文->中文: {original_text[:30]}... -> {translation.translated_text[:30]}...")
                    else:
                        segment.text_zh = original_text
                        if not warnings_issued:
                            logger.warning("翻译后端返回原文，可能是API未正确配置或调用失败。")
                            warnings_issued = True
                else:
                    segment.text_zh = original_text
                    if not warnings_issued:
                        logger.warning(f"翻译失败: {translation.error_message if hasattr(translation, 'error_message') else '未知错误'}")
                        warnings_issued = True
                
                segment.is_bilingual = True
                segment.bilingual_order = bilingual_order
            
            else:
                segment.text_zh = original_text
                segment.text_en = ""
                segment.is_bilingual = False
                logger.warning(f"[翻译跳过] 不支持的语言: {detected_lang}, 文本: {original_text[:30]}...")
            
            results.append(segment)
        
        logger.info(f"[翻译完成] 总计: {translation_count} 段, 成功: {success_count} 段")
        
        return results
    
    def translate_document(
        self,
        document: Any,
        source_language: Optional[str] = None,
        target_language: Optional[str] = None,
        bilingual_order: str = "zh_en",
        backend: Optional[str] = None,
    ) -> Any:
        """翻译整个字幕文档"""
        from subtitle_models import SubtitleDocument
        
        if source_language is None:
            source_language = document.original_language or self.source_language
        if target_language is None:
            target_language = self.target_language
        
        logger.info(f"开始翻译文档: {source_language} -> {target_language}")
        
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
        
        logger.info(f"文档翻译完成，共 {len(translated_segments)} 段")
        
        return new_document
    
    @property
    def available_backends(self) -> List[str]:
        return [key for key, translator in self.translators.items() if translator.is_initialized]
    
    def is_available(self) -> bool:
        """检查是否有可用的翻译后端（排除dummy）"""
        for key, translator in self.translators.items():
            if key != 'dummy' and translator.is_initialized:
                return True
        return False
    
    def has_real_translator(self) -> bool:
        """检查是否有真正的翻译器（非dummy）"""
        return self.is_available()
    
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
            backend=TranslationBackend.ONLINE,
            api_type="baidu",      # 添加这行
            app_id="20260502002605795",    # 添加这行
            api_key="RRDAlRQmiOHAfv1vfW1c",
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
    
    if not translator.has_real_translator():
        logger.warning("=" * 60)
        logger.warning("⚠️  未配置翻译后端")
        logger.warning("=" * 60)
        logger.warning("")
        logger.warning("双语字幕模式说明：")
        logger.warning("  - 中文字幕段：中文行显示原文，英文行留空")
        logger.warning("  - 英文字幕段：英文行显示原文，中文行留空")
        logger.warning("")
        logger.warning("如需完整翻译功能，请配置以下任一翻译后端：")
        logger.warning("")
        logger.warning("1. 在线翻译API（推荐，免费或低成本）：")
        logger.warning("   - 百度翻译：免费额度充足")
        logger.warning("   - 有道翻译：新用户免费")
        logger.warning("   - DeepL：提供免费API额度")
        logger.warning("")
        logger.warning("2. 本地翻译模型（完全离线）：")
        logger.warning("   - 安装 transformers 和 torch")
        logger.warning("   - 下载 Helsinki-NLP OPUS-MT 模型")
        logger.warning("")
        logger.warning("=" * 60)
    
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
