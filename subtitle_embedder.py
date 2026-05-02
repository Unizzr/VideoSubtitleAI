"""
字幕硬嵌入模块
使用FFmpeg将字幕烧录到视频文件中
"""

import os
import sys
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

from subtitle_models import SubtitleStyle, SubtitleDocument

logger = logging.getLogger(__name__)


class SubtitlePosition(Enum):
    """字幕位置枚举"""
    BOTTOM = "bottom"
    TOP = "top"
    MIDDLE = "middle"


@dataclass
class EmbeddingConfig:
    """字幕硬嵌入配置"""
    font_name: str = "Microsoft YaHei"
    font_size: int = 24
    primary_color: str = "&H00FFFFFF"
    outline_color: str = "&H00000000"
    back_color: str = "&H00000000"
    outline_width: int = 2
    shadow: int = 1
    position: SubtitlePosition = SubtitlePosition.BOTTOM
    margin_v: int = 40
    margin_h: int = 20
    bold: bool = False
    italic: bool = False
    video_quality: str = "high"
    video_codec: str = "libx264"
    audio_codec: str = "aac"
    audio_bitrate: str = "192k"
    crf: int = 23
    preset: str = "medium"
    use_gpu: bool = False


class SubtitleEmbedder:
    """
    字幕硬嵌入器
    使用FFmpeg将字幕烧录到视频中
    """
    
    PRESET_QUALITY = {
        'fast': {'crf': 28, 'preset': 'veryfast'},
        'normal': {'crf': 23, 'preset': 'medium'},
        'high': {'crf': 20, 'preset': 'slow'},
        'lossless': {'crf': 0, 'preset': 'ultrafast'},
    }
    
    def __init__(self, ffmpeg_path: Optional[str] = None):
        self.ffmpeg_path = ffmpeg_path or self._find_ffmpeg()
        self.ffprobe_path = self._find_ffprobe()
        
        if not self.ffmpeg_path:
            raise RuntimeError("未找到FFmpeg，请确保FFmpeg已安装并添加到系统PATH")
    
    def _find_ffmpeg(self) -> Optional[str]:
        ffmpeg_exe = 'ffmpeg.exe' if sys.platform == 'win32' else 'ffmpeg'
        
        which_result = shutil.which('ffmpeg')
        if which_result:
            return which_result
        
        if sys.platform == 'win32':
            common_paths = [
                r'C:\ffmpeg\bin\ffmpeg.exe',
                r'C:\Program Files\ffmpeg\bin\ffmpeg.exe',
                r'C:\Program Files (x86)\ffmpeg\bin\ffmpeg.exe',
            ]
            for path in common_paths:
                if os.path.exists(path):
                    return path
        
        return None
    
    def _find_ffprobe(self) -> Optional[str]:
        ffprobe_exe = 'ffprobe.exe' if sys.platform == 'win32' else 'ffprobe'
        
        which_result = shutil.which('ffprobe')
        if which_result:
            return which_result
        
        if self.ffmpeg_path:
            ffmpeg_dir = Path(self.ffmpeg_path).parent
            ffprobe_candidate = ffmpeg_dir / ffprobe_exe
            if ffprobe_candidate.exists():
                return str(ffprobe_candidate)
        
        return None
    
    def _run_ffmpeg_command(
        self,
        cmd: List[str],
        description: str = "执行FFmpeg命令",
        timeout: Optional[int] = None,
    ) -> Tuple[int, str, str]:
        full_cmd = [self.ffmpeg_path] + cmd
        
        logger.debug(f"执行FFmpeg命令: {' '.join(full_cmd)}")
        
        try:
            startupinfo = None
            if sys.platform == 'win32':
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                startupinfo.wShowWindow = subprocess.SW_HIDE
            
            result = subprocess.run(
                full_cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                startupinfo=startupinfo,
            )
            
            if result.returncode != 0:
                logger.error(f"FFmpeg命令失败: {description}")
                logger.error(f"命令: {' '.join(full_cmd)}")
                logger.error(f"错误输出: {result.stderr}")
                raise RuntimeError(f"FFmpeg执行失败: {result.stderr}")
            
            return result.returncode, result.stdout, result.stderr
            
        except FileNotFoundError as e:
            raise RuntimeError(f"找不到FFmpeg: {e}")
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"FFmpeg命令超时: {description}")
    
    def get_video_info(self, video_path: str) -> Dict[str, Any]:
        video_path = Path(video_path).resolve()
        
        if not video_path.exists():
            raise FileNotFoundError(f"视频文件不存在: {video_path}")
        
        info = {
            'path': str(video_path),
            'name': video_path.name,
            'size_bytes': video_path.stat().st_size,
        }
        
        if self.ffprobe_path:
            try:
                cmd = [
                    self.ffprobe_path,
                    '-v', 'quiet',
                    '-print_format', 'json',
                    '-show_format',
                    '-show_streams',
                    str(video_path),
                ]
                
                startupinfo = None
                if sys.platform == 'win32':
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                    startupinfo.wShowWindow = subprocess.SW_HIDE
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=30,
                    startupinfo=startupinfo,
                )
                
                if result.returncode == 0:
                    import json
                    probe_data = json.loads(result.stdout)
                    
                    format_info = probe_data.get('format', {})
                    streams = probe_data.get('streams', [])
                    
                    video_stream = None
                    audio_stream = None
                    
                    for stream in streams:
                        if stream.get('codec_type') == 'video':
                            video_stream = stream
                        elif stream.get('codec_type') == 'audio':
                            audio_stream = stream
                    
                    info['duration_seconds'] = float(format_info.get('duration', 0))
                    info['bitrate'] = int(format_info.get('bit_rate', 0))
                    
                    if video_stream:
                        info['video_codec'] = video_stream.get('codec_name')
                        info['width'] = int(video_stream.get('width', 0))
                        info['height'] = int(video_stream.get('height', 0))
                        info['fps'] = self._parse_fps(video_stream.get('r_frame_rate', '0/0'))
                    
                    if audio_stream:
                        info['audio_codec'] = audio_stream.get('codec_name')
                        info['audio_channels'] = int(audio_stream.get('channels', 0))
                        info['audio_sample_rate'] = int(audio_stream.get('sample_rate', 0))
                        
            except Exception as e:
                logger.warning(f"使用ffprobe获取视频信息失败: {e}")
        
        return info
    
    def _parse_fps(self, fps_str: str) -> float:
        try:
            if '/' in fps_str:
                num, den = fps_str.split('/')
                if int(den) == 0:
                    return 0.0
                return float(num) / float(den)
            return float(fps_str)
        except:
            return 0.0
    
    def _build_style_options(self, config: EmbeddingConfig) -> Dict[str, str]:
        options = {}
        
        options['FontName'] = config.font_name
        options['FontSize'] = str(config.font_size)
        options['PrimaryColour'] = config.primary_color
        options['OutlineColour'] = config.outline_color
        options['BackColour'] = config.back_color
        options['Outline'] = str(config.outline_width)
        options['Shadow'] = str(config.shadow)
        options['Bold'] = '1' if config.bold else '0'
        options['Italic'] = '1' if config.italic else '0'
        
        if config.position == SubtitlePosition.TOP:
            options['Alignment'] = '8'
        elif config.position == SubtitlePosition.MIDDLE:
            options['Alignment'] = '5'
        else:
            options['Alignment'] = '2'
        
        options['MarginV'] = str(config.margin_v)
        
        return options
    
    def _build_filter_complex(
        self,
        subtitle_path: str,
        config: EmbeddingConfig,
        video_info: Dict[str, Any],
    ) -> str:
        subtitle_ext = Path(subtitle_path).suffix.lower()
        
        style_opts = self._build_style_options(config)
        style_str = ','.join([f'{k}={v}' for k, v in style_opts.items()])
        
        if subtitle_ext == '.ass':
            filter_str = f"ass='{subtitle_path}'"
        else:
            filter_str = f"subtitles='{subtitle_path}':force_style='{style_str}'"
        
        return filter_str
    
    def embed_subtitles(
        self,
        video_path: str,
        subtitle_path: str,
        output_path: str,
        config: Optional[EmbeddingConfig] = None,
        progress_callback: Optional[callable] = None,
    ) -> Dict[str, Any]:
        video_path = Path(video_path).resolve()
        subtitle_path = Path(subtitle_path).resolve()
        output_path = Path(output_path).resolve()
        
        if not video_path.exists():
            raise FileNotFoundError(f"视频文件不存在: {video_path}")
        
        if not subtitle_path.exists():
            raise FileNotFoundError(f"字幕文件不存在: {subtitle_path}")
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        if config is None:
            config = EmbeddingConfig()
        
        video_info = self.get_video_info(str(video_path))
        
        subtitle_ext = subtitle_path.suffix.lower()
        
        temp_ass_path = None
        use_temp_ass = False
        
        if subtitle_ext not in ['.ass', '.ssa'] and subtitle_ext != '.srt':
            from subtitle_exporter import SubtitleImporter, SubtitleExporter
            
            importer = SubtitleImporter()
            doc = importer.import_from_file(str(subtitle_path))
            
            temp_dir = tempfile.gettempdir()
            temp_ass_path = Path(temp_dir) / f"temp_subtitle_{os.getpid()}.ass"
            
            exporter = SubtitleExporter(doc)
            exporter.export_to_file(str(temp_ass_path), format_type='ass')
            
            subtitle_path = temp_ass_path
            use_temp_ass = True
            subtitle_ext = '.ass'
        
        quality_settings = self.PRESET_QUALITY.get(
            config.video_quality.lower(),
            self.PRESET_QUALITY['normal']
        )
        
        cmd = []
        
        cmd.extend(['-i', str(video_path)])
        
        subtitle_path_str = str(subtitle_path).replace(':', '\\\\:').replace('\\', '/')
        
        if subtitle_ext in ['.ass', '.ssa']:
            filter_complex = f"ass='{subtitle_path_str}'"
        else:
            style_opts = self._build_style_options(config)
            style_str = ','.join([f'{k}={v}' for k, v in style_opts.items()])
            filter_complex = f"subtitles='{subtitle_path_str}':force_style='{style_str}'"
        
        cmd.extend(['-vf', filter_complex])
        
        if config.use_gpu:
            cmd.extend(['-c:v', 'h264_nvenc'])
            cmd.extend(['-preset', 'p6'])
            cmd.extend(['-cq', '22'])
        else:
            cmd.extend(['-c:v', config.video_codec])
            cmd.extend(['-crf', str(config.crf if config.crf else quality_settings['crf'])])
            cmd.extend(['-preset', quality_settings['preset']])
        
        cmd.extend(['-c:a', config.audio_codec])
        cmd.extend(['-b:a', config.audio_bitrate])
        
        cmd.extend(['-y', str(output_path)])
        
        logger.info(f"开始烧录字幕: {video_path.name} -> {output_path.name}")
        logger.info(f"字幕文件: {subtitle_path.name}")
        
        try:
            self._run_ffmpeg_command(cmd, "烧录字幕到视频")
            
            if not output_path.exists():
                raise RuntimeError(f"输出文件未生成: {output_path}")
            
            result = {
                'success': True,
                'input_video': str(video_path),
                'input_subtitle': str(subtitle_path),
                'output_video': str(output_path),
                'output_size_bytes': output_path.stat().st_size,
                'video_info': video_info,
                'config': {
                    'font_name': config.font_name,
                    'font_size': config.font_size,
                    'position': config.position.value,
                    'video_quality': config.video_quality,
                },
            }
            
            logger.info(f"字幕烧录完成: {output_path}")
            return result
            
        finally:
            if use_temp_ass and temp_ass_path and temp_ass_path.exists():
                try:
                    os.remove(temp_ass_path)
                except Exception:
                    pass
    
    def embed_subtitles_with_style(
        self,
        video_path: str,
        subtitle_path: str,
        output_path: str,
        style: SubtitleStyle,
        video_quality: str = "high",
        use_gpu: bool = False,
    ) -> Dict[str, Any]:
        position_map = {
            1: SubtitlePosition.LEFT,
            2: SubtitlePosition.BOTTOM,
            3: SubtitlePosition.RIGHT,
            5: SubtitlePosition.MIDDLE,
            8: SubtitlePosition.TOP,
        }
        
        position = position_map.get(style.alignment, SubtitlePosition.BOTTOM)
        
        config = EmbeddingConfig(
            font_name=style.font_name,
            font_size=style.font_size,
            primary_color=style.primary_color,
            outline_color=style.outline_color,
            back_color=style.back_color,
            outline_width=style.outline,
            shadow=style.shadow,
            position=position,
            margin_v=style.margin_v,
            bold=style.bold != 0,
            italic=style.italic != 0,
            video_quality=video_quality,
            use_gpu=use_gpu,
        )
        
        return self.embed_subtitles(
            video_path=video_path,
            subtitle_path=subtitle_path,
            output_path=output_path,
            config=config,
        )
    
    def create_preset_config(
        self,
        preset_name: str = "default",
    ) -> EmbeddingConfig:
        presets = {
            'default': EmbeddingConfig(),
            'chinese': EmbeddingConfig(
                font_name="Microsoft YaHei",
                font_size=24,
                outline_width=2,
                position=SubtitlePosition.BOTTOM,
            ),
            'english': EmbeddingConfig(
                font_name="Arial",
                font_size=20,
                outline_width=1,
                position=SubtitlePosition.BOTTOM,
            ),
            'top': EmbeddingConfig(
                font_name="Microsoft YaHei",
                font_size=24,
                position=SubtitlePosition.TOP,
            ),
            'large': EmbeddingConfig(
                font_name="Microsoft YaHei",
                font_size=36,
                outline_width=3,
            ),
            'small': EmbeddingConfig(
                font_name="Microsoft YaHei",
                font_size=16,
                outline_width=1,
            ),
        }
        
        return presets.get(preset_name.lower(), presets['default'])


def create_embedding_config_from_style(
    style: SubtitleStyle,
    video_quality: str = "high",
    use_gpu: bool = False,
) -> EmbeddingConfig:
    position_map = {
        1: SubtitlePosition.BOTTOM,
        2: SubtitlePosition.BOTTOM,
        3: SubtitlePosition.BOTTOM,
        5: SubtitlePosition.MIDDLE,
        8: SubtitlePosition.TOP,
    }
    
    return EmbeddingConfig(
        font_name=style.font_name,
        font_size=style.font_size,
        primary_color=style.primary_color,
        outline_color=style.outline_color,
        back_color=style.back_color,
        outline_width=style.outline,
        shadow=style.shadow,
        position=position_map.get(style.alignment, SubtitlePosition.BOTTOM),
        margin_v=style.margin_v,
        bold=style.bold != 0,
        italic=style.italic != 0,
        video_quality=video_quality,
        use_gpu=use_gpu,
    )
