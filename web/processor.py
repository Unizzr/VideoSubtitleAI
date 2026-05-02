"""
VideoSubtitleAI Web 版核心处理器
"""
import sys
import os
import traceback
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Callable
from concurrent.futures import ThreadPoolExecutor
import asyncio

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from .config import settings
from .tasks import ProcessingTask, ProcessingStage, TaskStatus


class WebSubtitleProcessor:
    _executor: Optional[ThreadPoolExecutor] = None
    _instance: Optional['WebSubtitleProcessor'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def _ensure_executor(self):
        if self._executor is None:
            self._executor = ThreadPoolExecutor(
                max_workers=1,
                thread_name_prefix="subtitle-processor"
            )
    
    def _get_ai_instance(self, model_name: str = "base"):
        print(f"[Processor] 初始化 VideoSubtitleAI，模型: {model_name}")
        
        from main import VideoSubtitleAI
        
        ai = VideoSubtitleAI(
            model_name=model_name,
            verbose=True,
        )
        ai.initialize()
        return ai
    
    def _get_enhanced_ai(self, model_name: str = "base"):
        print(f"[Processor] 初始化增强版 VideoSubtitleAI")
        
        from video_subtitle_enhanced import VideoSubtitleAIEnhanced
        from speech_recognizer import SpeechRecognizer
        
        try:
            import whisper
            whisper_model = whisper.load_model(model_name)
            base_recognizer = SpeechRecognizer(whisper_model=whisper_model, model_name=model_name)
            
            enhanced = VideoSubtitleAIEnhanced(
                base_recognizer=base_recognizer,
                whisper_model=whisper_model,
                verbose=True,
            )
            return enhanced
        except Exception as e:
            print(f"[Processor] 增强版初始化失败: {e}")
            return None
    
    def _extract_audio_sync(self, input_path: str, task: ProcessingTask) -> str:
        from audio_processor import AudioProcessor
        
        task.add_log(f"提取音频: {Path(input_path).name}", "INFO")
        
        audio_processor = AudioProcessor()
        temp_audio, is_temp = audio_processor.process_media_file(input_path)
        
        return temp_audio
    
    def _recognize_sync(
        self, 
        audio_path: str, 
        language: str, 
        model_name: str,
        task: ProcessingTask
    ) -> Dict[str, Any]:
        
        import whisper
        
        task.add_log(f"加载 Whisper 模型: {model_name}", "INFO")
        task.update_stage(ProcessingStage.RECOGNIZING_SPEECH, "加载模型...", 10)
        
        model = whisper.load_model(model_name)
        
        task.add_log(f"开始语音识别 (语言: {language})", "INFO")
        task.update_stage(ProcessingStage.RECOGNIZING_SPEECH, "语音识别中...", 15)
        
        result = model.transcribe(
            audio=audio_path,
            language=language if language != "auto" else None,
            task="transcribe",
            verbose=True,
        )
        
        detected_language = result.get('language', 'auto')
        task.add_log(f"检测到语言: {detected_language}", "INFO")
        
        return {
            'segments': result.get('segments', []),
            'language': detected_language,
            'language_name': detected_language,
        }
    
    def _export_subtitles_sync(
        self,
        segments: List[Dict],
        base_output_path: str,
        formats: List[str],
        task: ProcessingTask,
        options: Dict = None,
    ) -> Dict[str, str]:
        
        from subtitle_models import SubtitleDocument, SubtitleSegment, create_document_from_segments, SubtitleStyle
        from subtitle_exporter import SubtitleExporter, create_styled_ass_style
        
        output_files = {}
        doc = create_document_from_segments(segments)
        
        custom_style = None
        if options:
            font_size = options.get('font_size')
            font_color = options.get('font_color')
            outline_color = options.get('outline_color')
            outline_width = options.get('outline_width')
            position = options.get('position')
            margin_v = options.get('margin_v')
            
            if any([font_size, font_color, outline_color, outline_width, position, margin_v]):
                custom_style = SubtitleStyle.create_default_style()
                
                if font_size:
                    custom_style.font_size = font_size
                if outline_width:
                    custom_style.outline = outline_width
                if margin_v:
                    custom_style.margin_v = margin_v
                
                if font_color:
                    custom_style.update_color_from_hex(font_color, "primary")
                if outline_color:
                    custom_style.update_color_from_hex(outline_color, "outline")
                
                if position:
                    alignment_map = {'bottom': 2, 'middle': 5, 'top': 8}
                    custom_style.alignment = alignment_map.get(position, 2)
                
                task.add_log(f"使用自定义样式: font_size={font_size}, position={position}", "INFO")
        
        exporter = SubtitleExporter()
        
        if 'srt' in formats:
            srt_path = exporter.export_to_srt(doc, f"{base_output_path}.srt")
            output_files['srt'] = srt_path
            task.add_log(f"导出 SRT: {srt_path}", "INFO")
        
        if 'ass' in formats:
            style = custom_style if custom_style else create_styled_ass_style()
            ass_path = exporter.export_to_ass(doc, f"{base_output_path}.ass", style)
            output_files['ass'] = ass_path
            task.add_log(f"导出 ASS: {ass_path}", "INFO")
        
        if 'vtt' in formats:
            vtt_path = exporter.export_to_vtt(doc, f"{base_output_path}.vtt")
            output_files['vtt'] = vtt_path
            task.add_log(f"导出 VTT: {vtt_path}", "INFO")
        
        return output_files
    
    def _generate_bilingual_sync(
        self,
        segments: List[Dict],
        source_language: str,
        task: ProcessingTask,
    ) -> Tuple[List[Dict], bool]:
        
        try:
            from subtitle_translator import translate_segments_with_default
            
            task.add_log("开始生成双语字幕...", "INFO")
            task.update_stage(ProcessingStage.TRANSLATING, "翻译中...", 60)
            
            translated_segments = translate_segments_with_default(
                segments=segments,
                source_language=source_language if source_language != "auto" else 'zh',
                target_language='en' if source_language in ['zh', 'auto'] else 'zh',
            )
            
            return translated_segments, True
        except Exception as e:
            task.add_log(f"翻译功能不可用: {e}", "WARNING")
            return segments, False
    
    def _embed_subtitles_sync(
        self,
        video_path: str,
        subtitle_path: str,
        output_path: str,
        task: ProcessingTask,
        options: Dict = None,
    ) -> Optional[str]:
        
        try:
            from subtitle_embedder import SubtitleEmbedder, EmbeddingConfig, create_embedding_config_from_style
            from subtitle_models import SubtitleStyle
            
            task.add_log(f"嵌入字幕到视频...", "INFO")
            task.update_stage(ProcessingStage.EMBEDDING, "嵌入字幕中...", 85)
            
            style = SubtitleStyle()
            if options:
                if options.get('font_size'):
                    style.font_size = options.get('font_size')
                if options.get('font_color'):
                    style.font_color = options.get('font_color')
                if options.get('outline_color'):
                    style.outline_color = options.get('outline_color')
                if options.get('position'):
                    style.position = options.get('position')
            
            config = create_embedding_config_from_style(
                style=style,
                use_gpu=options.get('embed_gpu', False) if options else False,
            )
            
            embedder = SubtitleEmbedder()
            result = embedder.embed_subtitles(
                video_path=video_path,
                subtitle_path=subtitle_path,
                output_path=output_path,
                config=config,
            )
            
            if result.get('success'):
                task.add_log(f"字幕嵌入完成: {output_path}", "INFO")
                return output_path
            else:
                task.add_log(f"字幕嵌入失败: {result.get('error')}", "ERROR")
                return None
                
        except Exception as e:
            task.add_log(f"字幕嵌入异常: {e}\n{traceback.format_exc()}", "ERROR")
            return None
    
    def _process_file_sync(
        self,
        task: ProcessingTask,
    ) -> Dict[str, Any]:
        
        try:
            options = task.options or {}
            model_name = options.get('model', 'base')
            language = options.get('language', 'auto')
            formats = options.get('formats', ['srt'])
            enable_bilingual = options.get('bilingual', False)
            embed_video = options.get('embed_video', False)
            
            input_path = task.input_files[0] if task.input_files else None
            if not input_path:
                raise ValueError("没有输入文件")
            
            input_path = Path(input_path)
            if not input_path.exists():
                raise FileNotFoundError(f"输入文件不存在: {input_path}")
            
            is_video = settings.is_video_format(input_path.suffix)
            base_filename = input_path.stem
            
            output_base = settings.OUTPUT_DIR / task.task_id
            output_base.mkdir(parents=True, exist_ok=True)
            
            task.add_log(f"开始处理文件: {input_path.name}", "INFO")
            
            if is_video:
                task.update_stage(ProcessingStage.EXTRACTING_AUDIO, "提取音频...", 5)
                audio_path = self._extract_audio_sync(str(input_path), task)
                task.update_stage(ProcessingStage.RECOGNIZING_SPEECH, "语音识别...", 10)
            else:
                audio_path = str(input_path)
            
            recognition_result = self._recognize_sync(
                audio_path=audio_path,
                language=language,
                model_name=model_name,
                task=task,
            )
            
            segments = recognition_result.get('segments', [])
            detected_language = recognition_result.get('language', 'auto')
            
            task.add_log(f"识别完成，共 {len(segments)} 个字幕段", "INFO")
            task.update_stage(ProcessingStage.GENERATING_SUBTITLES, "生成字幕...", 50)
            
            if enable_bilingual:
                segments, bilingual_success = self._generate_bilingual_sync(
                    segments=segments,
                    source_language=detected_language,
                    task=task,
                )
                if bilingual_success:
                    task.add_log("双语字幕生成成功", "INFO")
            
            task.update_stage(ProcessingStage.EXPORTING, "导出字幕文件...", 70)
            
            base_output = str(output_base / base_filename)
            output_files = self._export_subtitles_sync(
                segments=segments,
                base_output_path=base_output,
                formats=formats,
                task=task,
                options=options,
            )
            
            if embed_video and is_video and output_files:
                subtitle_format = 'ass' if 'ass' in output_files else 'srt'
                if subtitle_format in output_files:
                    embedded_output = str(output_base / f"{base_filename}_subtitled.mp4")
                    embedded_path = self._embed_subtitles_sync(
                        video_path=str(input_path),
                        subtitle_path=output_files[subtitle_format],
                        output_path=embedded_output,
                        task=task,
                        options=options,
                    )
                    if embedded_path:
                        output_files['embedded'] = embedded_path
            
            task.update_stage(ProcessingStage.COMPLETED, "处理完成", 100)
            task.add_log("处理流程完成", "INFO")
            
            from subtitle_models import SubtitleSegment
            segments_dict = []
            for seg in segments:
                if isinstance(seg, SubtitleSegment):
                    segments_dict.append(seg.to_dict())
                elif isinstance(seg, dict):
                    segments_dict.append(seg)
                else:
                    segments_dict.append(str(seg))
            
            return {
                'success': True,
                'output_files': output_files,
                'segments': segments_dict,
                'detected_language': detected_language,
                'segment_count': len(segments_dict),
            }
            
        except Exception as e:
            error_msg = f"{str(e)}\n{traceback.format_exc()}"
            task.add_log(f"处理失败: {error_msg}", "ERROR")
            raise
    
    async def process_single_file(self, task: ProcessingTask) -> Optional[Dict[str, Any]]:
        
        self._ensure_executor()
        
        try:
            loop = asyncio.get_event_loop()
            
            result = await loop.run_in_executor(
                self._executor,
                lambda: self._process_file_sync(task)
            )
            
            if result and result.get('success'):
                task.output_files.update(result.get('output_files', {}))
                if result.get('segments'):
                    try:
                        from subtitle_models import SubtitleDocument, create_document_from_segments
                        doc = create_document_from_segments(result['segments'])
                        result['document_json'] = doc.to_json()
                        result['subtitle_document'] = doc.to_dict()
                    except Exception as e:
                        task.add_log(f"序列化字幕文档失败: {e}", "WARNING")
            
            return result
            
        except Exception as e:
            task.add_log(f"异步处理异常: {e}", "ERROR")
            return None
    
    async def process_batch(self, task: ProcessingTask) -> Optional[Dict[str, Any]]:
        
        results = []
        errors = []
        input_files = task.input_files
        total_files = len(input_files)
        
        task.progress.total_files = total_files
        
        for i, input_file in enumerate(input_files):
            if task.is_cancelled:
                task.add_log("任务被取消，停止处理", "INFO")
                break
            
            task.progress.processed_files = i
            task.add_log(f"处理文件 {i+1}/{total_files}: {Path(input_file).name}", "INFO")
            
            single_task = ProcessingTask(
                task_id=f"{task.task_id}_{i}",
                input_files=[input_file],
                options=task.options,
                metadata=task.metadata,
            )
            single_task.progress = task.progress
            
            try:
                result = await self.process_single_file(single_task)
                if result and result.get('success'):
                    results.append({
                        'input_file': input_file,
                        'output_files': result.get('output_files', {}),
                    })
                else:
                    errors.append({
                        'input_file': input_file,
                        'error': single_task.error or "处理失败",
                    })
            except Exception as e:
                errors.append({
                    'input_file': input_file,
                    'error': str(e),
                })
        
        return {
            'success': len(results) > 0,
            'total_files': total_files,
            'successful': len(results),
            'failed': len(errors),
            'results': results,
            'errors': errors,
        }


processor = WebSubtitleProcessor()
