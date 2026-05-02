"""
语音识别模块
基于OpenAI Whisper模型，实现本地离线语音识别
支持多语言识别、分句断句、时间轴对齐
"""

import os
import sys
import torch
import numpy as np
from pathlib import Path
from typing import Optional, List, Dict, Any, Union, Tuple
import logging

logger = logging.getLogger(__name__)


# 检查Whisper是否可用
try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    logger.warning("Whisper未安装，请运行: pip install openai-whisper")


class SpeechRecognizer:
    """
    语音识别器类
    基于Whisper模型实现本地离线语音识别
    """
    
    # Whisper支持的模型大小
    SUPPORTED_MODELS = {
        'tiny': {'size_mb': 39, 'params': '39M', 'speed': '最快', 'accuracy': '较低'},
        'base': {'size_mb': 74, 'params': '74M', 'speed': '快', 'accuracy': '中'},
        'small': {'size_mb': 244, 'params': '244M', 'speed': '中等', 'accuracy': '较高'},
        'medium': {'size_mb': 769, 'params': '769M', 'speed': '较慢', 'accuracy': '高'},
        'large': {'size_mb': 1550, 'params': '1550M', 'speed': '最慢', 'accuracy': '最高'},
        'large-v2': {'size_mb': 1550, 'params': '1550M', 'speed': '最慢', 'accuracy': '最高'},
        'large-v3': {'size_mb': 1550, 'params': '1550M', 'speed': '最慢', 'accuracy': '最高'},
    }
    
    # 支持的语言（Whisper支持约99种语言，这里列出常用的）
    SUPPORTED_LANGUAGES = {
        'auto': '自动检测',
        'zh': '中文',
        'en': '英文',
        'ja': '日文',
        'ko': '韩文',
        'fr': '法文',
        'de': '德文',
        'es': '西班牙文',
        'ru': '俄文',
        'pt': '葡萄牙文',
        'it': '意大利文',
    }
    
    def __init__(
        self,
        model_name: str = 'base',
        device: Optional[str] = None,
        model_dir: Optional[str] = None,
        download_root: Optional[str] = None
    ):
        """
        初始化语音识别器
        
        Args:
            model_name: Whisper模型名称 (tiny, base, small, medium, large, large-v2, large-v3)
            device: 运行设备 ('cpu' 或 'cuda')，如为None则自动选择
            model_dir: 模型目录路径
            download_root: 模型下载根目录
        """
        if not WHISPER_AVAILABLE:
            raise ImportError(
                "Whisper未安装，请运行: pip install openai-whisper\n"
                "注意：Whisper需要PyTorch，请确保PyTorch已正确安装"
            )
        
        # 验证模型名称
        model_name = model_name.lower()
        if model_name not in self.SUPPORTED_MODELS:
            raise ValueError(
                f"不支持的模型: {model_name}\n"
                f"支持的模型: {list(self.SUPPORTED_MODELS.keys())}"
            )
        
        self.model_name = model_name
        self.model = None
        
        # 设置设备
        if device is None:
            self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        else:
            self.device = device.lower()
            if self.device not in ['cpu', 'cuda']:
                raise ValueError(f"不支持的设备: {device}，支持: cpu, cuda")
        
        # 设置模型下载目录
        self.model_dir = model_dir or download_root
        if self.model_dir:
            self.model_dir = Path(self.model_dir).resolve()
        
        logger.info(f"初始化语音识别器，模型: {model_name}, 设备: {self.device}")
        logger.info(f"模型配置: {self.SUPPORTED_MODELS[model_name]}")
    
    def _get_model_download_path(self) -> Optional[str]:
        """
        获取模型下载路径
        
        Returns:
            模型下载路径或None
        """
        if self.model_dir:
            return str(self.model_dir)
        return None
    
    def load_model(self, force_reload: bool = False):
        """
        加载Whisper模型
        
        Args:
            force_reload: 是否强制重新加载
        """
        if self.model is not None and not force_reload:
            logger.info("模型已加载，跳过加载")
            return
        
        logger.info(f"正在加载Whisper模型: {self.model_name}")
        logger.info(f"设备: {self.device}")
        
        try:
            download_root = self._get_model_download_path()
            
            self.model = whisper.load_model(
                name=self.model_name,
                device=self.device,
                download_root=download_root
            )
            
            logger.info(f"模型加载成功: {self.model_name}")
            
            # 打印模型信息
            param_count = sum(p.numel() for p in self.model.parameters())
            logger.info(f"模型参数量: {param_count / 1e6:.1f}M")
            
        except Exception as e:
            logger.exception(f"模型加载失败: {e}")
            raise RuntimeError(f"加载Whisper模型失败: {e}")
    
    def unload_model(self):
        """
        卸载模型，释放显存/内存
        """
        if self.model is not None:
            del self.model
            self.model = None
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            logger.info("模型已卸载，显存已释放")
    
    def _format_segment(self, segment: Dict[str, Any]) -> Dict[str, Any]:
        """
        格式化识别结果段
        
        Args:
            segment: Whisper原始segment
            
        Returns:
            格式化后的segment
        """
        return {
            'id': segment.get('id', 0),
            'start': round(float(segment.get('start', 0)), 3),
            'end': round(float(segment.get('end', 0)), 3),
            'text': segment.get('text', '').strip(),
            'language': segment.get('language', 'unknown'),
            'tokens': segment.get('tokens', []),
            'avg_logprob': segment.get('avg_logprob', 0.0),
            'no_speech_prob': segment.get('no_speech_prob', 0.0),
        }
    
    def recognize(
        self,
        audio_path: str,
        language: str = 'auto',
        task: str = 'transcribe',
        temperature: Union[float, Tuple[float, ...]] = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0),
        compression_ratio_threshold: Optional[float] = 2.4,
        logprob_threshold: Optional[float] = -1.0,
        no_speech_threshold: Optional[float] = 0.6,
        condition_on_previous_text: bool = True,
        initial_prompt: Optional[str] = None,
        word_timestamps: bool = False,
        verbose: bool = False,
        progress_callback: Optional[callable] = None,
    ) -> Dict[str, Any]:
        """
        执行语音识别
        
        Args:
            audio_path: 音频文件路径（必须是16kHz单声道WAV格式）
            language: 语言代码 ('auto'为自动检测，或指定如'zh', 'en'等)
            task: 任务类型 ('transcribe'转录, 'translate'翻译为英文)
            temperature: 采样温度，越低越确定
            compression_ratio_threshold: 压缩比阈值，超过此值则认为重复/无意义
            logprob_threshold: 对数概率阈值，低于此值则认为低质量
            no_speech_threshold: 无语音概率阈值，超过此值则认为是静音
            condition_on_previous_text: 是否基于前文生成
            initial_prompt: 初始提示词
            word_timestamps: 是否输出词级时间戳
            verbose: 是否输出详细信息
            progress_callback: 进度回调函数
            
        Returns:
            识别结果字典，包含:
            - 'text': 完整文本
            - 'segments': 分段结果列表
            - 'language': 检测到的语言
            - 'segments_info': 格式化的分段信息
        """
        # 确保模型已加载
        if self.model is None:
            self.load_model()
        
        audio_path = Path(audio_path).resolve()
        if not audio_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {audio_path}")
        
        # 验证语言参数
        language = language.lower()
        if language not in self.SUPPORTED_LANGUAGES and language != 'auto':
            logger.warning(f"不支持的语言代码: {language}，将使用自动检测")
            language = 'auto'
        
        # 验证任务类型
        if task not in ['transcribe', 'translate']:
            raise ValueError(f"不支持的任务类型: {task}，支持: transcribe, translate")
        
        logger.info(f"开始语音识别: {audio_path}")
        logger.info(f"语言: {self.SUPPORTED_LANGUAGES.get(language, language)}, 任务: {task}")
        
        try:
            # 调用Whisper进行识别
            result = self.model.transcribe(
                audio=str(audio_path),
                language=None if language == 'auto' else language,
                task=task,
                temperature=temperature,
                compression_ratio_threshold=compression_ratio_threshold,
                logprob_threshold=logprob_threshold,
                no_speech_threshold=no_speech_threshold,
                condition_on_previous_text=condition_on_previous_text,
                initial_prompt=initial_prompt,
                word_timestamps=word_timestamps,
                verbose=verbose,
            )
            
            # 处理结果
            detected_language = result.get('language', 'unknown')
            full_text = result.get('text', '').strip()
            segments = result.get('segments', [])
            
            # 格式化segment信息
            formatted_segments = []
            for seg in segments:
                formatted = self._format_segment(seg)
                formatted_segments.append(formatted)
            
            # 构建返回结果
            recognition_result = {
                'text': full_text,
                'segments': formatted_segments,
                'language': detected_language,
                'language_name': self.SUPPORTED_LANGUAGES.get(detected_language, detected_language),
                'segments_info': formatted_segments,
                'audio_path': str(audio_path),
                'model_used': self.model_name,
                'task': task,
            }
            
            # 输出统计信息
            segment_count = len(formatted_segments)
            logger.info(f"语音识别完成: {audio_path}")
            logger.info(f"检测语言: {detected_language} ({self.SUPPORTED_LANGUAGES.get(detected_language, '未知')})")
            logger.info(f"分段数量: {segment_count}")
            logger.info(f"总字数: {len(full_text)}")
            
            return recognition_result
            
        except Exception as e:
            logger.exception(f"语音识别失败: {e}")
            raise RuntimeError(f"语音识别过程中发生错误: {e}")
    
    def detect_language(
        self,
        audio_path: str,
        load_asr_model: bool = False,
    ) -> Dict[str, Any]:
        """
        仅检测音频语言，不进行完整转录
        这比完整转录更快，仅使用音频开头约30秒
        
        Args:
            audio_path: 音频文件路径
            load_asr_model: 是否使用完整ASR模型进行检测
            
        Returns:
            语言检测结果
        """
        audio_path = Path(audio_path).resolve()
        if not audio_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {audio_path}")
        
        logger.info(f"检测音频语言: {audio_path}")
        
        try:
            # 加载音频并提取mel频谱
            audio = whisper.load_audio(str(audio_path))
            audio = whisper.pad_or_trim(audio)
            
            # 确保模型已加载
            if self.model is None:
                self.load_model()
            
            # 检测语言
            mel = whisper.log_mel_spectrogram(audio).to(self.model.device)
            _, probs = self.model.detect_language(mel)
            
            # 获取最可能的语言
            detected_lang = max(probs, key=probs.get)
            confidence = probs[detected_lang]
            
            # 按置信度排序的前5种语言
            top_languages = sorted(
                [(lang, prob) for lang, prob in probs.items()],
                key=lambda x: x[1],
                reverse=True
            )[:5]
            
            result = {
                'detected_language': detected_lang,
                'language_name': self.SUPPORTED_LANGUAGES.get(detected_lang, detected_lang),
                'confidence': float(confidence),
                'top_languages': [
                    {
                        'language': lang,
                        'language_name': self.SUPPORTED_LANGUAGES.get(lang, lang),
                        'confidence': float(prob)
                    }
                    for lang, prob in top_languages
                ]
            }
            
            logger.info(f"语言检测完成: 检测到 {detected_lang} ({result['language_name']})，置信度: {confidence:.2%}")
            
            return result
            
        except Exception as e:
            logger.exception(f"语言检测失败: {e}")
            raise RuntimeError(f"语言检测过程中发生错误: {e}")
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        获取当前模型的信息
        
        Returns:
            模型信息字典
        """
        info = {
            'model_name': self.model_name,
            'model_info': self.SUPPORTED_MODELS.get(self.model_name, {}),
            'device': self.device,
            'is_loaded': self.model is not None,
            'supported_languages': self.SUPPORTED_LANGUAGES,
            'supported_models': self.SUPPORTED_MODELS,
        }
        
        if self.model is not None:
            param_count = sum(p.numel() for p in self.model.parameters())
            info['parameter_count'] = param_count
            info['parameter_count_mb'] = f"{param_count / 1e6:.1f}M"
        
        return info
    
    def is_gpu_available(self) -> bool:
        """
        检查GPU是否可用
        
        Returns:
            GPU是否可用
        """
        return torch.cuda.is_available()
    
    def get_device_info(self) -> Dict[str, Any]:
        """
        获取设备信息
        
        Returns:
            设备信息字典
        """
        info = {
            'current_device': self.device,
            'gpu_available': torch.cuda.is_available(),
        }
        
        if torch.cuda.is_available():
            info['gpu_count'] = torch.cuda.device_count()
            info['gpu_name'] = torch.cuda.get_device_name(0)
            info['gpu_memory'] = f"{torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB"
        
        return info
