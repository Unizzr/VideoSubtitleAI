"""
语言检测优化模块
支持多语言混合场景的识别
实现分段语言检测、自动切换语言模型
"""

import os
import sys
import re
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import numpy as np

logger = logging.getLogger(__name__)


LANGUAGE_NAMES = {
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
    'auto': '自动检测',
}


CHINESE_CHARS = set()
for codepoint in range(0x4e00, 0x9fff + 1):
    CHINESE_CHARS.add(chr(codepoint))

JAPANESE_HIRAGANA = set()
for codepoint in range(0x3040, 0x309f + 1):
    JAPANESE_HIRAGANA.add(chr(codepoint))

JAPANESE_KATAKANA = set()
for codepoint in range(0x30a0, 0x30ff + 1):
    JAPANESE_KATAKANA.add(chr(codepoint))

KOREAN_HANGUL = set()
for codepoint in range(0xac00, 0xd7a3 + 1):
    KOREAN_HANGUL.add(chr(codepoint))


@dataclass
class LanguageDetectionResult:
    """语言检测结果"""
    language: str = 'unknown'
    language_name: str = '未知'
    confidence: float = 0.0
    top_languages: List[Dict[str, Any]] = field(default_factory=list)
    detection_method: str = 'unknown'
    is_mixed: bool = False
    mixed_languages: List[str] = field(default_factory=list)


@dataclass
class SegmentLanguageInfo:
    """段落语言信息"""
    segment_index: int = 0
    start_time: float = 0.0
    end_time: float = 0.0
    text: str = ''
    detected_language: str = 'unknown'
    confidence: float = 0.0
    language_scores: Dict[str, float] = field(default_factory=dict)


class LanguageDetector:
    """
    增强语言检测器
    支持：
    1. 基于字符特征的快速语言检测
    2. 多语言混合检测
    3. 段落级语言分析
    4. 与Whisper模型集成的高精度检测
    """
    
    def __init__(self, whisper_model=None):
        self.whisper_model = whisper_model
        self._language_detector = None
    
    def detect_language_from_text(self, text: str) -> LanguageDetectionResult:
        """
        基于文本内容快速检测语言
        """
        if not text or not text.strip():
            return LanguageDetectionResult(
                language='unknown',
                language_name='未知',
                confidence=0.0,
                detection_method='text_analysis',
            )
        
        scores = self._calculate_language_scores(text)
        
        if not scores:
            return LanguageDetectionResult(
                language='unknown',
                language_name='未知',
                confidence=0.0,
                detection_method='text_analysis',
            )
        
        sorted_languages = sorted(
            scores.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        top_lang, top_confidence = sorted_languages[0]
        
        top_languages = []
        for lang, conf in sorted_languages[:5]:
            if conf > 0.01:
                top_languages.append({
                    'language': lang,
                    'language_name': LANGUAGE_NAMES.get(lang, lang),
                    'confidence': conf,
                })
        
        mixed_languages = []
        for lang, conf in sorted_languages[1:]:
            if conf > 0.15 and top_confidence - conf < 0.5:
                mixed_languages.append(lang)
        
        is_mixed = len(mixed_languages) > 0
        
        return LanguageDetectionResult(
            language=top_lang,
            language_name=LANGUAGE_NAMES.get(top_lang, top_lang),
            confidence=top_confidence,
            top_languages=top_languages,
            detection_method='text_analysis',
            is_mixed=is_mixed,
            mixed_languages=mixed_languages,
        )
    
    def _calculate_language_scores(self, text: str) -> Dict[str, float]:
        """
        计算各种语言的得分
        """
        scores = {}
        total_chars = len(text)
        
        if total_chars == 0:
            return scores
        
        chinese_count = 0
        japanese_count = 0
        korean_count = 0
        latin_count = 0
        cyrillic_count = 0
        digit_count = 0
        symbol_count = 0
        
        for char in text:
            if char in CHINESE_CHARS:
                chinese_count += 1
            elif char in JAPANESE_HIRAGANA or char in JAPANESE_KATAKANA:
                japanese_count += 1
            elif char in KOREAN_HANGUL:
                korean_count += 1
            elif '\u0400' <= char <= '\u04ff' or '\u0500' <= char <= '\u052f':
                cyrillic_count += 1
            elif ('a' <= char <= 'z') or ('A' <= char <= 'Z'):
                latin_count += 1
            elif char.isdigit():
                digit_count += 1
            elif char.isspace():
                continue
            else:
                symbol_count += 1
        
        meaningful_chars = chinese_count + japanese_count + korean_count + latin_count + cyrillic_count
        if meaningful_chars == 0:
            meaningful_chars = 1
        
        if chinese_count > 0:
            chinese_ratio = chinese_count / meaningful_chars
            
            if japanese_count > 0:
                ja_ratio = japanese_count / meaningful_chars
                if ja_ratio > 0.1:
                    scores['ja'] = ja_ratio * 0.8
                    scores['zh'] = chinese_ratio * 0.6
                else:
                    scores['zh'] = chinese_ratio
            else:
                scores['zh'] = chinese_ratio
        
        if japanese_count > 0 and 'ja' not in scores:
            ja_ratio = japanese_count / meaningful_chars
            scores['ja'] = ja_ratio
        
        if korean_count > 0:
            ko_ratio = korean_count / meaningful_chars
            scores['ko'] = ko_ratio
        
        if latin_count > 0:
            en_ratio = latin_count / meaningful_chars
            
            if en_ratio > 0.1:
                word_count = len(re.findall(r'\b[a-zA-Z]{2,}\b', text))
                if word_count >= 2:
                    scores['en'] = min(1.0, en_ratio + 0.2)
                else:
                    scores['en'] = en_ratio * 0.5
        
        if cyrillic_count > 0:
            ru_ratio = cyrillic_count / meaningful_chars
            scores['ru'] = ru_ratio
        
        if not scores and latin_count > 0:
            scores['en'] = 0.5
        
        total_score = sum(scores.values())
        if total_score > 0:
            normalized_scores = {k: v / total_score for k, v in scores.items()}
        else:
            normalized_scores = scores
        
        return normalized_scores
    
    def detect_language_with_whisper(
        self,
        audio_path: str,
        sample_duration: float = 30.0,
    ) -> LanguageDetectionResult:
        """
        使用Whisper模型进行高精度语言检测
        """
        if self.whisper_model is None:
            return LanguageDetectionResult(
                language='unknown',
                language_name='未知',
                confidence=0.0,
                detection_method='whisper_unavailable',
            )
        
        try:
            import whisper
            
            audio = whisper.load_audio(audio_path)
            audio = whisper.pad_or_trim(audio)
            
            mel = whisper.log_mel_spectrogram(audio).to(self.whisper_model.device)
            
            _, probs = self.whisper_model.detect_language(mel)
            
            detected_lang = max(probs, key=probs.get)
            confidence = probs[detected_lang]
            
            top_languages = []
            for lang, prob in sorted(probs.items(), key=lambda x: x[1], reverse=True)[:5]:
                if prob > 0.01:
                    top_languages.append({
                        'language': lang,
                        'language_name': LANGUAGE_NAMES.get(lang, lang),
                        'confidence': float(prob),
                    })
            
            return LanguageDetectionResult(
                language=detected_lang,
                language_name=LANGUAGE_NAMES.get(detected_lang, detected_lang),
                confidence=float(confidence),
                top_languages=top_languages,
                detection_method='whisper_model',
            )
            
        except Exception as e:
            logger.error(f"Whisper语言检测失败: {e}")
            return LanguageDetectionResult(
                language='unknown',
                language_name='未知',
                confidence=0.0,
                detection_method='whisper_error',
            )
    
    def analyze_segments_language(
        self,
        segments: List[Dict[str, Any]],
    ) -> List[SegmentLanguageInfo]:
        """
        分析每个段落的语言
        """
        results = []
        
        for idx, seg in enumerate(segments):
            text = seg.get('text', '') if isinstance(seg, dict) else getattr(seg, 'text', '')
            start = seg.get('start', 0.0) if isinstance(seg, dict) else getattr(seg, 'start', 0.0)
            end = seg.get('end', 0.0) if isinstance(seg, dict) else getattr(seg, 'end', 0.0)
            
            detection = self.detect_language_from_text(text)
            
            seg_info = SegmentLanguageInfo(
                segment_index=idx,
                start_time=start,
                end_time=end,
                text=text,
                detected_language=detection.language,
                confidence=detection.confidence,
                language_scores={lang: info['confidence'] for lang, info in 
                                 [(l['language'], l) for l in detection.top_languages]},
            )
            
            results.append(seg_info)
        
        return results
    
    def detect_mixed_language_scenes(
        self,
        segments: List[Dict[str, Any]],
        threshold: float = 0.3,
    ) -> Dict[str, Any]:
        """
        检测多语言混合场景
        """
        segment_languages = self.analyze_segments_language(segments)
        
        language_distribution = {}
        for seg_info in segment_languages:
            lang = seg_info.detected_language
            if lang not in language_distribution:
                language_distribution[lang] = 0
            language_distribution[lang] += 1
        
        total_segments = len(segment_languages)
        if total_segments == 0:
            return {
                'is_mixed': False,
                'primary_language': 'unknown',
                'languages': [],
                'segments': [],
            }
        
        language_ratios = {
            lang: count / total_segments 
            for lang, count in language_distribution.items()
        }
        
        significant_languages = [
            lang for lang, ratio in language_ratios.items() 
            if ratio >= threshold and lang != 'unknown'
        ]
        
        is_mixed = len(significant_languages) > 1
        
        primary_language = max(
            language_ratios.items(),
            key=lambda x: x[1]
        )[0] if language_ratios else 'unknown'
        
        language_segments = {}
        for lang in significant_languages:
            language_segments[lang] = [
                seg for seg in segment_languages 
                if seg.detected_language == lang
            ]
        
        return {
            'is_mixed': is_mixed,
            'primary_language': primary_language,
            'primary_language_name': LANGUAGE_NAMES.get(primary_language, primary_language),
            'languages': significant_languages,
            'language_names': [LANGUAGE_NAMES.get(lang, lang) for lang in significant_languages],
            'language_distribution': language_distribution,
            'language_ratios': language_ratios,
            'segment_languages': segment_languages,
            'language_segments': language_segments,
            'threshold': threshold,
        }
    
    def get_optimal_language_for_transcription(
        self,
        segments: List[Dict[str, Any]],
        prefer_multilingual: bool = True,
    ) -> Dict[str, Any]:
        """
        获取最优的转录语言设置
        """
        mixed_info = self.detect_mixed_language_scenes(segments)
        
        if mixed_info['is_mixed'] and prefer_multilingual:
            return {
                'language': 'auto',
                'language_name': '自动检测（多语言混合）',
                'is_mixed': True,
                'languages': mixed_info['languages'],
                'recommendation': '使用auto模式，Whisper会自动切换语言模型',
                'details': mixed_info,
            }
        else:
            primary = mixed_info['primary_language']
            return {
                'language': primary if primary != 'unknown' else 'auto',
                'language_name': LANGUAGE_NAMES.get(primary, '自动检测'),
                'is_mixed': False,
                'languages': [primary] if primary != 'unknown' else [],
                'recommendation': f'使用{primary}模式以获得最佳识别效果',
                'details': mixed_info,
            }


class MultilingualSpeechRecognizer:
    """
    多语言语音识别增强器
    针对多语言混合场景优化识别效果
    """
    
    def __init__(self, base_recognizer=None, whisper_model=None):
        self.base_recognizer = base_recognizer
        self.whisper_model = whisper_model
        self.language_detector = LanguageDetector(whisper_model=whisper_model)
    
    def recognize_with_language_detection(
        self,
        audio_path: str,
        language: str = 'auto',
        task: str = 'transcribe',
        **kwargs,
    ) -> Dict[str, Any]:
        """
        带语言检测的语音识别
        """
        if self.whisper_model is None and self.base_recognizer is None:
            raise RuntimeError("没有可用的语音识别模型")
        
        if self.base_recognizer:
            result = self.base_recognizer.recognize(
                audio_path=audio_path,
                language=language,
                task=task,
                **kwargs,
            )
        else:
            try:
                import whisper
                
                result = self.whisper_model.transcribe(
                    audio=str(audio_path),
                    language=None if language == 'auto' else language,
                    task=task,
                    **kwargs,
                )
                
                detected_language = result.get('language', 'unknown')
                segments = result.get('segments', [])
                
                formatted_segments = []
                for seg in segments:
                    formatted = {
                        'id': seg.get('id', 0),
                        'start': round(float(seg.get('start', 0)), 3),
                        'end': round(float(seg.get('end', 0)), 3),
                        'text': seg.get('text', '').strip(),
                        'language': seg.get('language', detected_language),
                        'tokens': seg.get('tokens', []),
                        'avg_logprob': seg.get('avg_logprob', 0.0),
                        'no_speech_prob': seg.get('no_speech_prob', 0.0),
                    }
                    formatted_segments.append(formatted)
                
                result = {
                    'text': result.get('text', '').strip(),
                    'segments': formatted_segments,
                    'language': detected_language,
                    'language_name': LANGUAGE_NAMES.get(detected_language, detected_language),
                    'segments_info': formatted_segments,
                    'audio_path': audio_path,
                    'task': task,
                }
                
            except Exception as e:
                logger.error(f"Whisper识别失败: {e}")
                raise
        
        segments = result.get('segments', [])
        
        if segments:
            mixed_info = self.language_detector.detect_mixed_language_scenes(segments)
            
            result['language_analysis'] = {
                'is_mixed': mixed_info['is_mixed'],
                'languages': mixed_info.get('languages', []),
                'language_names': mixed_info.get('language_names', []),
                'primary_language': mixed_info.get('primary_language', 'unknown'),
                'language_ratios': mixed_info.get('language_ratios', {}),
            }
        
        return result
    
    def analyze_and_suggest_language(
        self,
        audio_path: str,
        segments: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        分析音频并建议最佳语言设置
        """
        suggestions = {}
        
        if segments:
            mixed_info = self.language_detector.detect_mixed_language_scenes(segments)
            
            suggestions['segment_analysis'] = mixed_info
            
            if mixed_info['is_mixed']:
                suggestions['recommended_language'] = 'auto'
                suggestions['recommendation'] = (
                    f"检测到多语言混合场景（{', '.join(mixed_info['language_names'])}），"
                    f"建议使用auto模式以获得最佳识别效果"
                )
                suggestions['is_mixed'] = True
            else:
                primary = mixed_info['primary_language']
                suggestions['recommended_language'] = primary if primary != 'unknown' else 'auto'
                suggestions['recommendation'] = (
                    f"检测到主要语言为{mixed_info['primary_language_name']}，"
                    f"建议使用该语言以获得最佳识别效果"
                )
                suggestions['is_mixed'] = False
        
        if self.whisper_model:
            whisper_result = self.language_detector.detect_language_with_whisper(audio_path)
            suggestions['whisper_detection'] = {
                'language': whisper_result.language,
                'language_name': whisper_result.language_name,
                'confidence': whisper_result.confidence,
                'top_languages': whisper_result.top_languages,
            }
        
        return suggestions


def is_chinese_text(text: str) -> bool:
    """
    快速判断文本是否主要是中文
    """
    if not text:
        return False
    
    chinese_count = 0
    total_chars = 0
    
    for char in text:
        if char.isspace() or char.isdigit():
            continue
        total_chars += 1
        if char in CHINESE_CHARS:
            chinese_count += 1
    
    if total_chars == 0:
        return False
    
    return chinese_count / total_chars > 0.5


def is_english_text(text: str) -> bool:
    """
    快速判断文本是否主要是英文
    """
    if not text:
        return False
    
    english_count = 0
    total_chars = 0
    
    for char in text:
        if char.isspace() or char.isdigit():
            continue
        total_chars += 1
        if ('a' <= char <= 'z') or ('A' <= char <= 'Z'):
            english_count += 1
    
    if total_chars == 0:
        return False
    
    return english_count / total_chars > 0.6


def classify_text_language(text: str) -> Tuple[str, float]:
    """
    分类文本语言，返回(语言代码, 置信度)
    """
    if not text or not text.strip():
        return ('unknown', 0.0)
    
    detector = LanguageDetector()
    result = detector.detect_language_from_text(text)
    
    return (result.language, result.confidence)
