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
import re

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
        
        logger.info(f"FFmpeg路径: {self.ffmpeg_path}")
        self._check_ffmpeg_version()
    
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
    
    def _check_ffmpeg_version(self):
        """检查FFmpeg版本和可用滤镜"""
        try:
            startupinfo = None
            if sys.platform == 'win32':
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                startupinfo.wShowWindow = subprocess.SW_HIDE
            
            result = subprocess.run(
                [self.ffmpeg_path, '-version'],
                capture_output=True,
                text=True,
                startupinfo=startupinfo,
                timeout=10,
            )
            
            if result.returncode == 0:
                lines = result.stdout.split('\n')
                if lines:
                    version_line = lines[0].strip()
                    logger.info(f"FFmpeg版本: {version_line}")
        except Exception as e:
            logger.warning(f"检查FFmpeg版本失败: {e}")
    
    def _escape_path_for_filter(self, path: str) -> str:
        """
        为FFmpeg滤镜转义路径
        
        FFmpeg的subtitles/ass滤镜中的路径需要特殊处理：
        - Windows路径中的冒号需要转义为 \:
        - 反斜杠需要转义或替换为正斜杠
        - 如果路径包含空格或特殊字符，可能需要额外处理
        """
        escaped = str(path)
        
        if sys.platform == 'win32':
            escaped = escaped.replace('\\', '/')
            escaped = escaped.replace(':', '\\:')
        
        return escaped
    
    def _run_ffmpeg_command(
        self,
        cmd: List[str],
        description: str = "执行FFmpeg命令",
        timeout: Optional[int] = None,
    ) -> Tuple[int, str, str]:
        full_cmd = [self.ffmpeg_path] + cmd
        
        cmd_str = ' '.join([f'"{c}"' if ' ' in c else c for c in full_cmd])
        logger.debug(f"执行FFmpeg命令: {cmd_str}")
        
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
                error_output = result.stderr.strip()
                error_summary = self._parse_ffmpeg_error(error_output)
                
                logger.error(f"FFmpeg命令失败: {description}")
                logger.error(f"完整命令: {cmd_str}")
                logger.error(f"错误摘要: {error_summary}")
                
                full_error_msg = f"FFmpeg执行失败: {error_summary}\n详细错误: {error_output[:2000]}"
                raise RuntimeError(full_error_msg)
            
            return result.returncode, result.stdout, result.stderr
            
        except FileNotFoundError as e:
            raise RuntimeError(f"找不到FFmpeg: {e}")
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"FFmpeg命令超时: {description}")
    
    def _parse_ffmpeg_error(self, stderr: str) -> str:
        """解析FFmpeg错误输出，提取关键错误信息"""
        error_patterns = [
            (r'No such filter:.*?(\w+)', "滤镜不存在: {}"),
            (r'Unable to parse option value.*?"(.*?)"', "选项值解析错误: {}"),
            (r'Invalid.*?file.*?(?:\')(.*?)(?:\')', "文件无效或不存在: {}"),
            (r'Permission denied', "权限被拒绝"),
            (r'Out of memory', "内存不足"),
            (r'Invalid data found when processing input', "输入文件格式错误或损坏"),
            (r'Error while opening encoder', "编码器打开失败"),
            (r'Cannot allocate memory', "无法分配内存"),
            (r'Assertion.*failed', "FFmpeg内部错误"),
        ]
        
        for pattern, template in error_patterns:
            match = re.search(pattern, stderr, re.IGNORECASE)
            if match:
                return template.format(*match.groups())
        
        lines = stderr.strip().split('\n')
        error_lines = [l for l in lines if 'error' in l.lower() or 'Error' in l]
        
        if error_lines:
            return error_lines[-1][:100]
        
        if lines:
            for line in reversed(lines):
                if line.strip() and not line.startswith('['):
                    return line.strip()[:100]
        
        return "未知错误"
    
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
            
            logger.info(f"转换字幕格式到ASS: {subtitle_ext}")
            
            try:
                importer = SubtitleImporter()
                doc = importer.import_from_file(str(subtitle_path))
                
                temp_dir = tempfile.gettempdir()
                temp_ass_path = Path(temp_dir) / f"temp_subtitle_{os.getpid()}.ass"
                
                exporter = SubtitleExporter(doc)
                exporter.export_to_file(str(temp_ass_path), format_type='ass')
                
                subtitle_path = temp_ass_path
                use_temp_ass = True
                subtitle_ext = '.ass'
                
                logger.info(f"临时ASS文件: {temp_ass_path}")
            except Exception as e:
                logger.error(f"字幕格式转换失败: {e}")
                raise RuntimeError(f"无法将字幕转换为ASS格式: {e}")
        
        quality_settings = self.PRESET_QUALITY.get(
            config.video_quality.lower(),
            self.PRESET_QUALITY['normal']
        )
        
        cmd = []
        
        cmd.extend(['-i', str(video_path)])
        
        escaped_subtitle_path = self._escape_path_for_filter(str(subtitle_path))
        
        style_opts = self._build_style_options(config)
        style_str = ','.join([f'{k}={v}' for k, v in style_opts.items()])
        
        if subtitle_ext in ['.ass', '.ssa']:
            logger.info(f"使用ASS字幕: {subtitle_path.name}")
            filter_complex = f"ass='{escaped_subtitle_path}'"
        else:
            logger.info(f"使用SRT字幕，应用样式: font_size={config.font_size}, position={config.position.value}")
            filter_complex = f"subtitles='{escaped_subtitle_path}':force_style='{style_str}'"
        
        logger.debug(f"滤镜参数: {filter_complex}")
        
        cmd.extend(['-vf', filter_complex])
        
        if config.use_gpu:
            logger.info("使用GPU加速 (NVENC)")
            cmd.extend(['-c:v', 'h264_nvenc'])
            cmd.extend(['-preset', 'p6'])
            cmd.extend(['-cq', '22'])
        else:
            cmd.extend(['-c:v', config.video_codec])
            actual_crf = config.crf if config.crf != 23 else quality_settings['crf']
            cmd.extend(['-crf', str(actual_crf)])
            cmd.extend(['-preset', quality_settings['preset']])
        
        cmd.extend(['-c:a', config.audio_codec])
        cmd.extend(['-b:a', config.audio_bitrate])
        
        cmd.extend(['-y', str(output_path)])
        
        logger.info(f"开始烧录字幕: {video_path.name} -> {output_path.name}")
        logger.info(f"字幕文件: {subtitle_path.name}")
        logger.info(f"视频质量: {config.video_quality}")
        
        try:
            self._run_ffmpeg_command(cmd, "烧录字幕到视频", timeout=None)
            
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
                    'use_gpu': config.use_gpu,
                },
            }
            
            logger.info(f"字幕烧录完成: {output_path}")
            return result
            
        except Exception as e:
            error_msg = str(e)
            
            if "No such filter" in error_msg or "Invalid" in error_msg:
                additional_help = self._get_troubleshooting_help(error_msg, str(subtitle_path))
                if additional_help:
                    error_msg = f"{error_msg}\n\n解决建议:\n{additional_help}"
            
            raise RuntimeError(error_msg)
            
        finally:
            if use_temp_ass and temp_ass_path and temp_ass_path.exists():
                try:
                    os.remove(temp_ass_path)
                    logger.debug(f"已删除临时文件: {temp_ass_path}")
                except Exception:
                    pass
    
    def _get_troubleshooting_help(self, error_msg: str, subtitle_path: str) -> str:
        """根据错误信息提供解决建议"""
        help_texts = []
        
        if "No such filter" in error_msg:
            help_texts.append("• FFmpeg版本可能过旧或缺少滤镜支持")
            help_texts.append("• 建议安装完整版本的FFmpeg (https://www.gyan.dev/ffmpeg/builds/)")
            help_texts.append("• 下载 'ffmpeg-release-full_build' 版本")
        
        if "Invalid" in error_msg and "subtitles" in error_msg.lower():
            help_texts.append("• 字幕文件路径可能包含特殊字符")
            help_texts.append("• 尝试将字幕文件和视频文件移动到简单路径（如 C:\\Videos\\）")
            help_texts.append("• 避免路径中包含空格、中文或特殊字符")
        
        if "Cannot find" in error_msg or "No such file" in error_msg:
            help_texts.append(f"• 检查字幕文件是否存在: {subtitle_path}")
            help_texts.append("• 确保FFmpeg有权限读取该文件")
        
        return '\n'.join(help_texts)
    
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
