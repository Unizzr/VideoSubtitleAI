"""
视频字幕处理核心模块
集成现有的 VideoSubtitleAI 功能到 Web 版本
"""
import asyncio
import logging
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from concurrent.futures import ThreadPoolExecutor

from .config import settings
from .tasks import ProcessingTask, ProcessingStage, TaskStatus

logger = logging.getLogger(__name__)

_executor = ThreadPoolExecutor(max_workers=2)


class VideoSubtitleProcessor:
    _instance: Optional['VideoSubtitleProcessor'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._ai_instance = None
        self._enhancer_instance = None
        self._lock = asyncio.Lock()
        self._initialized = True
        
        logger.info("VideoSubtitleProcessor initialized")
    
    def _get_ai(self, model_name: str = "base", device: str = None):
        if self._ai_instance is None:
            from main import VideoSubtitleAI
            self._ai_instance = VideoSubtitleAI(
                model_name=model_name,
                device=device,
                verbose=True,
            )
        return self._ai_instance
    
    def _get_enhancer(self, whisper_model=None, ffmpeg_path=None):
        if self._enhancer_instance is None:
            from video_subtitle_enhanced import VideoSubtitleAIEnhanced
            self._enhancer_instance = VideoSubtitleAIEnhanced(
                whisper_model=whisper_model,
                ffmpeg_path=ffmpeg_path,
                verbose=True,
            )
        return self._enhancer_instance
    
    async def process_single_file(
        self,
        task: ProcessingTask,
    ) -> Dict[str, Any]:
        input_file = task.input_files[0] if task.input_files else None
        if not input_file:
            raise ValueError("No input file specified")
        
        input_path = Path(input_file)
        options = task.options
        
        model_name = options.get('model', settings.DEFAULT_MODEL)
        language = options.get('language', settings.DEFAULT_LANGUAGE)
        formats = options.get('formats', ['srt'])
        enable_bilingual = options.get('bilingual', False)
        enable_embedding = options.get('embed_video', False)
        
        style_options = {
            'style': options.get('style', 'default'),
            'font_name': options.get('font_name'),
            'font_size': options.get('font_size'),
            'font_color': options.get('font_color'),
            'outline_color': options.get('outline_color'),
            'outline_width': options.get('outline_width'),
            'position': options.get('position', 'bottom'),
            'margin_v': options.get('margin_v'),
        }
        
        task.progress.total_files = 1
        task.progress.current_file = input_path.name
        
        def sync_process():
            from main import VideoSubtitleAI
            from video_subtitle_enhanced import VideoSubtitleAIEnhanced
            from subtitle_models import create_default_style, SubtitleDocument
            from subtitle_exporter import SubtitleImporter, SubtitleExporter
            
            ai = VideoSubtitleAI(
                model_name=model_name,
                verbose=True,
            )
            ai.initialize()
            ai.load_model()
            
            task.update_progress(
                ProcessingStage.EXTRACTING_AUDIO,
                "提取音频",
                5.0,
                f"正在处理: {input_path.name}"
            )
            
            base_result = ai.process_single_file(
                input_path=str(input_path),
                language=language,
            )
            
            task.update_progress(
                ProcessingStage.RECOGNIZING_SPEECH,
                "语音识别",
                30.0,
                "识别完成，正在处理字幕..."
            )
            
            temp_audio_path = None
            is_temp = False
            try:
                from audio_processor import AudioProcessor
                audio_processor = AudioProcessor()
                temp_audio_path, is_temp = audio_processor.process_media_file(str(input_path))
                
                recognition_result = ai.speech_recognizer.recognize(
                    audio_path=temp_audio_path,
                    language=language,
                    verbose=True,
                )
            finally:
                if is_temp and temp_audio_path:
                    ai.audio_processor.cleanup_temp_file(temp_audio_path)
            
            task.update_progress(
                ProcessingStage.GENERATING_SUBTITLES,
                "生成字幕",
                60.0,
                "正在生成字幕文档..."
            )
            
            enhancer = VideoSubtitleAIEnhanced(
                base_recognizer=ai.speech_recognizer,
                whisper_model=ai.speech_recognizer.model,
                verbose=True,
            )
            
            preset_styles = enhancer.get_preset_styles()
            style = preset_styles.get(style_options['style'], create_default_style())
            
            if style_options.get('font_name'):
                style.font_name = style_options['font_name']
            if style_options.get('font_size'):
                style.font_size = style_options['font_size']
            if style_options.get('font_color'):
                from subtitle_exporter import hex_to_ass_color
                style.primary_color = hex_to_ass_color(style_options['font_color'])
            if style_options.get('outline_color'):
                from subtitle_exporter import hex_to_ass_color
                style.outline_color = hex_to_ass_color(style_options['outline_color'])
            if style_options.get('outline_width') is not None:
                style.outline = style_options['outline_width']
            if style_options.get('margin_v') is not None:
                style.margin_v = style_options['margin_v']
            
            pos = style_options.get('position', 'bottom')
            if pos == 'top':
                style.alignment = 8
            elif pos == 'middle':
                style.alignment = 5
            else:
                style.alignment = 2
            
            doc, enhancement_info = enhancer.process_with_enhancement(
                recognition_result=recognition_result,
                source_language=language,
                enable_bilingual=enable_bilingual,
            )
            
            output_base = settings.OUTPUT_DIR / input_path.stem
            output_base.mkdir(parents=True, exist_ok=True)
            
            task.update_progress(
                ProcessingStage.EXPORTING,
                "导出字幕",
                75.0,
                f"正在导出 {', '.join(formats).upper()} 格式..."
            )
            
            export_formats = []
            for fmt in formats:
                if fmt == 'ass':
                    export_formats.append('ssa')
                else:
                    export_formats.append(fmt)
            
            output_files = enhancer.export_to_multiple_formats(
                document=doc,
                base_output_path=str(output_base / input_path.stem),
                formats=export_formats,
                default_style=style,
            )
            
            result_files = {}
            for fmt, path in output_files.items():
                if fmt == 'ssa':
                    result_files['ass'] = path
                else:
                    result_files[fmt] = path
            
            task.update_progress(
                ProcessingStage.EXPORTING,
                "导出完成",
                85.0,
                "字幕导出完成"
            )
            
            if enable_embedding and settings.is_video_format(input_path.suffix):
                task.update_progress(
                    ProcessingStage.EMBEDDING,
                    "嵌入字幕",
                    90.0,
                    "正在将字幕嵌入视频..."
                )
                
                try:
                    from subtitle_embedder import SubtitleEmbedder, EmbeddingConfig
                    
                    embedder = SubtitleEmbedder()
                    ass_path = result_files.get('ass') or result_files.get('srt')
                    
                    if ass_path:
                        embed_output = output_base / f"{input_path.stem}_subtitled.mp4"
                        
                        embed_config = EmbeddingConfig(
                            output_path=str(embed_output),
                            quality=options.get('embed_quality', 'high'),
                            use_gpu=options.get('embed_gpu', False),
                        )
                        
                        embedded_path = embedder.embed_subtitles(
                            video_path=str(input_path),
                            subtitle_path=ass_path,
                            config=embed_config,
                        )
                        
                        result_files['embedded_video'] = embedded_path
                        task.add_log(f"字幕嵌入完成: {embed_output}")
                        
                except Exception as e:
                    task.add_log(f"字幕嵌入失败: {e}", "warning")
                    logger.warning(f"Embedding failed: {e}")
            
            ai.unload_model()
            
            return {
                'input_path': str(input_path),
                'output_files': result_files,
                'language': base_result.get('language'),
                'language_name': base_result.get('language_name'),
                'segment_count': base_result.get('segment_count'),
                'total_characters': base_result.get('total_characters'),
                'subtitle_document': doc.to_dict(),
                'enhancement_info': enhancement_info,
            }
        
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(_executor, sync_process)
        
        task.output_files = result.get('output_files', {})
        task.progress.processed_files = 1
        
        task.update_progress(
            ProcessingStage.COMPLETED,
            "处理完成",
            100.0,
            f"处理完成: {input_path.name}"
        )
        
        return result
    
    async def process_batch(
        self,
        task: ProcessingTask,
    ) -> Dict[str, Any]:
        input_files = task.input_files
        if not input_files:
            raise ValueError("No input files specified")
        
        options = task.options
        total_files = len(input_files)
        task.progress.total_files = total_files
        
        results = []
        errors = []
        
        for idx, input_file in enumerate(input_files):
            input_path = Path(input_file)
            task.progress.current_file = input_path.name
            task.progress.processed_files = idx
            
            try:
                single_task = ProcessingTask(
                    task_id=f"{task.task_id}_{idx}",
                    input_files=[input_file],
                    options=options,
                )
                single_task.progress = task.progress
                
                result = await self.process_single_file(single_task)
                results.append(result)
                
                task.progress.progress = (idx + 1) / total_files * 90
                task.add_log(f"处理完成: {input_path.name}")
                
            except Exception as e:
                error_msg = f"处理失败 {input_path.name}: {e}"
                errors.append({'file': input_file, 'error': str(e)})
                task.add_log(error_msg, "error")
                logger.error(error_msg)
        
        return {
            'total_files': total_files,
            'processed_files': len(results),
            'failed_files': len(errors),
            'results': results,
            'errors': errors,
        }


# 全局处理器实例
processor = VideoSubtitleProcessor()
