"""
VideoSubtitleAI 增强版主模块
整合双语字幕、字幕编辑、多格式导出、硬嵌入等所有新功能
"""

import os
import sys
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Callable
from dataclasses import dataclass, field

from subtitle_models import (
    SubtitleSegment, SubtitleStyle, SubtitleDocument,
    create_document_from_segments, create_default_style
)
from subtitle_translator import (
    SubtitleTranslator, TranslationBackend, get_translator,
    translate_segments_with_default, create_bilingual_document
)
from subtitle_editor import (
    SubtitleEditor, EditOperation, create_editor_from_segments
)
from subtitle_exporter import (
    SubtitleExporter, SubtitleImporter,
    create_styled_ass_style, create_bilingual_style,
    SUPPORTED_EXPORT_FORMATS
)
from subtitle_embedder import (
    SubtitleEmbedder, EmbeddingConfig, SubtitlePosition,
    create_embedding_config_from_style
)
from language_detector import (
    LanguageDetector, MultilingualSpeechRecognizer,
    LANGUAGE_NAMES, is_chinese_text, is_english_text, classify_text_language
)


logger = logging.getLogger(__name__)


@dataclass
class EnhancedProcessingResult:
    """增强版处理结果"""
    success: bool = False
    input_path: str = ''
    output_files: Dict[str, str] = field(default_factory=dict)
    document: Optional[SubtitleDocument] = None
    language_detection: Dict[str, Any] = field(default_factory=dict)
    segment_count: int = 0
    statistics: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class VideoSubtitleAIEnhanced:
    """
    VideoSubtitleAI 增强版主类
    整合所有新功能：
    - 双语字幕生成
    - 字幕编辑（撤销/重做）
    - 多格式导出（SRT/ASS/VTT）
    - 字幕硬嵌入
    - 样式美化
    - 语言检测优化
    """
    
    def __init__(
        self,
        base_recognizer=None,
        whisper_model=None,
        ffmpeg_path: Optional[str] = None,
        verbose: bool = False,
    ):
        self.base_recognizer = base_recognizer
        self.whisper_model = whisper_model
        self.ffmpeg_path = ffmpeg_path
        self.verbose = verbose
        
        self.language_detector = LanguageDetector(whisper_model=whisper_model)
        self.multilingual_recognizer = MultilingualSpeechRecognizer(
            base_recognizer=base_recognizer,
            whisper_model=whisper_model
        )
        
        self._embedder: Optional[SubtitleEmbedder] = None
        self._translator: Optional[SubtitleTranslator] = None
        self._importer: Optional[SubtitleImporter] = None
    
    def get_embedder(self) -> SubtitleEmbedder:
        if self._embedder is None:
            try:
                self._embedder = SubtitleEmbedder(ffmpeg_path=self.ffmpeg_path)
            except Exception as e:
                logger.warning(f"字幕嵌入器初始化失败: {e}")
                raise
        return self._embedder
    
    def get_translator(self) -> SubtitleTranslator:
        if self._translator is None:
            self._translator = get_translator()
        return self._translator
    
    def get_importer(self) -> SubtitleImporter:
        if self._importer is None:
            self._importer = SubtitleImporter()
        return self._importer
    
    def process_with_enhancement(
        self,
        recognition_result: Dict[str, Any],
        source_language: str = 'auto',
        enable_bilingual: bool = False,
        target_language: str = 'en',
        bilingual_order: str = 'zh_en',
        translation_backend: str = 'auto',
    ) -> Tuple[SubtitleDocument, Dict[str, Any]]:
        """
        处理识别结果，生成增强版字幕文档
        """
        segments = recognition_result.get('segments', [])
        detected_lang = recognition_result.get('language', 'auto')
        language_analysis = recognition_result.get('language_analysis', {})
        
        if language_analysis.get('is_mixed', False):
            logger.info(f"检测到多语言混合场景: {language_analysis.get('language_names', [])}")
        
        doc = create_document_from_segments(segments)
        
        for seg in doc.segments:
            lang, conf = classify_text_language(seg.text)
            seg.language = lang
        
        enhancement_info = {
            'detected_language': detected_lang,
            'language_analysis': language_analysis,
            'is_mixed': language_analysis.get('is_mixed', False),
            'languages': language_analysis.get('languages', []),
        }
        
        if enable_bilingual:
            doc = self._generate_bilingual_subtitles(
                doc,
                source_language=source_language if source_language != 'auto' else detected_lang,
                target_language=target_language,
                bilingual_order=bilingual_order,
                translation_backend=translation_backend,
            )
            enhancement_info['bilingual_enabled'] = True
            enhancement_info['bilingual_order'] = bilingual_order
        
        return doc, enhancement_info
    
    def _generate_bilingual_subtitles(
        self,
        document: SubtitleDocument,
        source_language: str = 'zh',
        target_language: str = 'en',
        bilingual_order: str = 'zh_en',
        translation_backend: str = 'auto',
    ) -> SubtitleDocument:
        """
        生成双语字幕
        """
        translator = self.get_translator()
        
        if not translator.is_available():
            logger.warning("翻译后端不可用，将仅保留原语言字幕")
            return document
        
        segments_data = []
        for seg in document.segments:
            segments_data.append({
                'id': seg.id,
                'start': seg.start,
                'end': seg.end,
                'text': seg.text,
                'language': seg.language,
            })
        
        bilingual_doc = create_bilingual_document(
            segments=segments_data,
            source_language=source_language,
            target_language=target_language,
            bilingual_order=bilingual_order,
            translator=translator,
        )
        
        return bilingual_doc
    
    def export_to_multiple_formats(
        self,
        document: SubtitleDocument,
        base_output_path: str,
        formats: List[str] = None,
        default_style: Optional[SubtitleStyle] = None,
        video_resolution: Tuple[int, int] = (1920, 1080),
    ) -> Dict[str, str]:
        """
        导出为多种字幕格式
        """
        if formats is None:
            formats = ['srt', 'ass']
        
        base_path = Path(base_output_path)
        output_files = {}
        
        exporter = SubtitleExporter(document)
        
        if default_style:
            exporter.document.styles[default_style.name] = default_style
        
        for fmt in formats:
            fmt = fmt.lower().strip()
            if fmt not in SUPPORTED_EXPORT_FORMATS:
                logger.warning(f"不支持的格式: {fmt}，跳过")
                continue
            
            output_file = str(base_path.parent / f"{base_path.stem}.{fmt}")
            
            try:
                if fmt == 'ass':
                    actual_path = exporter.export_to_file(
                        output_file,
                        format_type='ass',
                        video_resolution=video_resolution,
                        default_style=default_style,
                    )
                elif fmt == 'vtt':
                    actual_path = exporter.export_to_file(
                        output_file,
                        format_type='vtt',
                        add_style=True,
                    )
                else:
                    actual_path = exporter.export_to_file(
                        output_file,
                        format_type=fmt,
                    )
                
                output_files[fmt] = actual_path
                logger.info(f"已导出 {fmt.upper()} 格式: {actual_path}")
                
            except Exception as e:
                logger.error(f"导出 {fmt} 格式失败: {e}")
        
        return output_files
    
    def embed_subtitles_to_video(
        self,
        video_path: str,
        subtitle_path: str,
        output_path: str,
        style: Optional[SubtitleStyle] = None,
        config: Optional[EmbeddingConfig] = None,
        video_quality: str = 'high',
        use_gpu: bool = False,
    ) -> Dict[str, Any]:
        """
        将字幕硬嵌入到视频中
        """
        embedder = self.get_embedder()
        
        if style and not config:
            config = create_embedding_config_from_style(
                style=style,
                video_quality=video_quality,
                use_gpu=use_gpu,
            )
        elif not config:
            config = EmbeddingConfig(
                video_quality=video_quality,
                use_gpu=use_gpu,
            )
        
        result = embedder.embed_subtitles(
            video_path=video_path,
            subtitle_path=subtitle_path,
            output_path=output_path,
            config=config,
        )
        
        return result
    
    def analyze_language_from_segments(
        self,
        segments: List[Dict[str, Any]],
        threshold: float = 0.3,
    ) -> Dict[str, Any]:
        """
        分析字幕段的语言分布
        """
        return self.language_detector.detect_mixed_language_scenes(
            segments=segments,
            threshold=threshold,
        )
    
    def create_editor_from_document(
        self,
        document: SubtitleDocument,
    ) -> SubtitleEditor:
        """
        从字幕文档创建编辑器
        """
        return SubtitleEditor(document=document)
    
    def create_editor_from_file(
        self,
        subtitle_path: str,
    ) -> SubtitleEditor:
        """
        从字幕文件创建编辑器
        """
        importer = self.get_importer()
        doc = importer.import_from_file(subtitle_path)
        return SubtitleEditor(document=doc)
    
    def process_single_file_enhanced(
        self,
        recognition_result: Dict[str, Any],
        input_path: str,
        output_path: Optional[str] = None,
        enable_bilingual: bool = False,
        source_language: str = 'auto',
        target_language: str = 'en',
        bilingual_order: str = 'zh_en',
        export_formats: List[str] = None,
        enable_embedding: bool = False,
        embedding_output_path: Optional[str] = None,
        style: Optional[SubtitleStyle] = None,
        video_quality: str = 'high',
        use_gpu_for_embedding: bool = False,
    ) -> EnhancedProcessingResult:
        """
        增强版单文件处理流程
        """
        result = EnhancedProcessingResult(
            input_path=input_path,
        )
        
        try:
            input_path_obj = Path(input_path)
            
            if output_path is None:
                output_base = input_path_obj.parent / input_path_obj.stem
            else:
                output_path_obj = Path(output_path)
                output_base = output_path_obj.parent / output_path_obj.stem
            
            doc, enhancement_info = self.process_with_enhancement(
                recognition_result=recognition_result,
                source_language=source_language,
                enable_bilingual=enable_bilingual,
                target_language=target_language,
                bilingual_order=bilingual_order,
            )
            
            result.document = doc
            result.language_detection = enhancement_info
            result.segment_count = len(doc.segments)
            
            if export_formats is None:
                export_formats = ['srt']
            
            default_style = style or create_default_style()
            
            output_files = self.export_to_multiple_formats(
                document=doc,
                base_output_path=str(output_base),
                formats=export_formats,
                default_style=default_style,
            )
            
            result.output_files = output_files
            
            if enable_embedding:
                if not self._is_video_file(input_path):
                    result.warnings.append("输入不是视频文件，跳过字幕嵌入")
                else:
                    if 'ass' in output_files:
                        subtitle_for_embedding = output_files['ass']
                    elif 'srt' in output_files:
                        subtitle_for_embedding = output_files['srt']
                    else:
                        first_format = next(iter(output_files.keys()), None)
                        subtitle_for_embedding = output_files.get(first_format) if first_format else None
                    
                    if subtitle_for_embedding:
                        if embedding_output_path is None:
                            embedding_output = str(input_path_obj.parent / f"{input_path_obj.stem}_subtitled.mp4")
                        else:
                            embedding_output = embedding_output_path
                        
                        try:
                            embed_result = self.embed_subtitles_to_video(
                                video_path=input_path,
                                subtitle_path=subtitle_for_embedding,
                                output_path=embedding_output,
                                style=default_style,
                                video_quality=video_quality,
                                use_gpu=use_gpu_for_embedding,
                            )
                            
                            result.output_files['embedded_video'] = embedding_output
                            logger.info(f"字幕硬嵌入完成: {embedding_output}")
                            
                        except Exception as e:
                            result.errors.append(f"字幕嵌入失败: {e}")
                            logger.error(f"字幕嵌入失败: {e}")
                    else:
                        result.errors.append("没有可用的字幕文件用于嵌入")
            
            result.statistics = {
                'segment_count': len(doc.segments),
                'is_bilingual': doc.is_bilingual,
                'languages': enhancement_info.get('languages', []),
                'exported_formats': list(output_files.keys()),
            }
            
            result.success = True
            
        except Exception as e:
            result.success = False
            result.errors.append(str(e))
            logger.error(f"增强处理失败: {e}")
        
        return result
    
    def _is_video_file(self, path: str) -> bool:
        video_extensions = {'.mp4', '.mkv', '.avi', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.ts', '.m2ts'}
        return Path(path).suffix.lower() in video_extensions
    
    def get_supported_formats(self) -> Dict[str, str]:
        return SUPPORTED_EXPORT_FORMATS.copy()
    
    def get_preset_styles(self) -> Dict[str, SubtitleStyle]:
        return {
            'default': create_default_style(),
            'chinese_large': SubtitleStyle(
                name='ChineseLarge',
                font_name='Microsoft YaHei',
                font_size=48,
                primary_color='&H00FFFFFF',
                outline_color='&H00000000',
                outline=3,
                shadow=2,
                alignment=2,
                margin_v=60,
            ),
            'english': SubtitleStyle(
                name='English',
                font_name='Arial',
                font_size=28,
                primary_color='&H00FFFFFF',
                outline_color='&H00000000',
                outline=2,
                shadow=1,
                alignment=2,
                margin_v=40,
            ),
            'yellow': SubtitleStyle(
                name='Yellow',
                font_name='Microsoft YaHei',
                font_size=48,
                primary_color='&H0000FFFF',
                outline_color='&H00000000',
                outline=3,
                shadow=2,
                alignment=2,
            ),
            'cyan': SubtitleStyle(
                name='Cyan',
                font_name='Microsoft YaHei',
                font_size=48,
                primary_color='&H00FFFF00',
                outline_color='&H00000000',
                outline=3,
                shadow=2,
                alignment=2,
            ),
            'top': SubtitleStyle(
                name='Top',
                font_name='Microsoft YaHei',
                font_size=40,
                primary_color='&H00FFFFFF',
                outline_color='&H00000000',
                outline=2,
                shadow=1,
                alignment=8,
                margin_v=40,
            ),
        }
