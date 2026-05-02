"""
音频处理模块
支持从MP4、MOV、AVI等视频文件中提取音频，以及处理MP3、WAV等音频文件
"""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class AudioProcessor:
    """
    音频处理器类
    负责音视频格式转换和音频提取
    """
    
    # 支持的视频格式
    SUPPORTED_VIDEO_FORMATS = {'.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.webm'}
    # 支持的音频格式
    SUPPORTED_AUDIO_FORMATS = {'.mp3', '.wav', '.m4a', '.flac', '.aac', '.ogg', '.wma'}
    
    def __init__(self, ffmpeg_path: Optional[str] = None):
        """
        初始化音频处理器
        
        Args:
            ffmpeg_path: FFmpeg可执行文件路径，如为None则尝试从PATH中查找
        """
        self.ffmpeg_path = ffmpeg_path or self._find_ffmpeg()
        if not self.ffmpeg_path:
            raise RuntimeError("未找到FFmpeg，请确保FFmpeg已安装并添加到系统PATH中")
    
    def _find_ffmpeg(self) -> Optional[str]:
        """
        在系统中查找FFmpeg可执行文件
        
        查找顺序：
        1. 环境变量 FFMPEG_PATH 或 FFMPEG_BIN
        2. 常见的FFmpeg安装位置
        3. 系统PATH环境变量
        
        Returns:
            FFmpeg路径或None
        """
        ffmpeg_exe = 'ffmpeg.exe' if os.name == 'nt' else 'ffmpeg'
        
        # 1. 检查环境变量
        env_paths = [
            os.environ.get('FFMPEG_PATH'),
            os.environ.get('FFMPEG_BIN'),
            os.environ.get('FFMPEG'),
        ]
        
        for env_path in env_paths:
            if env_path:
                env_path = os.path.expanduser(env_path)
                # 如果是目录，拼接ffmpeg.exe
                if os.path.isdir(env_path):
                    candidate = os.path.join(env_path, ffmpeg_exe)
                    if os.path.exists(candidate):
                        return candidate
                # 如果是文件路径
                elif os.path.exists(env_path):
                    return env_path
        
        # 2. 检查常见的FFmpeg安装位置（Windows）
        if os.name == 'nt':
            common_paths = [
                r'C:\ffmpeg\bin',
                r'C:\Program Files\ffmpeg\bin',
                r'C:\Program Files (x86)\ffmpeg\bin',
                os.path.join(os.environ.get('LOCALAPPDATA', ''), 'ffmpeg', 'bin'),
                os.path.join(os.environ.get('USERPROFILE', ''), 'ffmpeg', 'bin'),
                os.path.join(os.environ.get('USERPROFILE', ''), 'scoop', 'shims'),
                os.path.join(os.environ.get('USERPROFILE', ''), 'scoop', 'apps', 'ffmpeg', 'current', 'bin'),
                r'C:\ProgramData\chocolatey\bin',
            ]
            
            for path in common_paths:
                candidate = os.path.join(path, ffmpeg_exe)
                if os.path.exists(candidate):
                    return candidate
            
            # 检查 WinGet 安装的 FFmpeg（Gyan.FFmpeg）
            winget_packages = os.path.join(
                os.environ.get('LOCALAPPDATA', ''),
                'Microsoft', 'WinGet', 'Packages'
            )
            if os.path.exists(winget_packages):
                try:
                    # 查找包含 ffmpeg 的文件夹
                    for item in os.listdir(winget_packages):
                        item_path = os.path.join(winget_packages, item)
                        if os.path.isdir(item_path) and 'ffmpeg' in item.lower():
                            # 在该目录下查找 ffmpeg.exe
                            for root, dirs, files in os.walk(item_path):
                                if ffmpeg_exe in files:
                                    return os.path.join(root, ffmpeg_exe)
                except Exception:
                    pass
        
        # 3. 检查系统PATH环境变量
        for path in os.environ.get('PATH', '').split(os.pathsep):
            ffmpeg_full_path = os.path.join(path, ffmpeg_exe)
            if os.path.exists(ffmpeg_full_path):
                return ffmpeg_full_path
        
        return None
    
    def is_supported_format(self, file_path: str) -> bool:
        """
        检查文件是否为支持的音视频格式
        
        Args:
            file_path: 文件路径
            
        Returns:
            是否支持
        """
        ext = Path(file_path).suffix.lower()
        return ext in self.SUPPORTED_VIDEO_FORMATS or ext in self.SUPPORTED_AUDIO_FORMATS
    
    def is_video_file(self, file_path: str) -> bool:
        """
        检查是否为视频文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            是否为视频文件
        """
        ext = Path(file_path).suffix.lower()
        return ext in self.SUPPORTED_VIDEO_FORMATS
    
    def extract_audio_from_video(
        self, 
        video_path: str, 
        output_path: Optional[str] = None,
        sample_rate: int = 16000,
        channels: int = 1
    ) -> str:
        """
        从视频文件中提取音频
        
        Args:
            video_path: 视频文件路径
            output_path: 输出音频文件路径，如为None则生成临时文件
            sample_rate: 采样率，默认16kHz（Whisper要求）
            channels: 声道数，默认1（单声道）
            
        Returns:
            提取的音频文件路径
            
        Raises:
            RuntimeError: 提取失败时抛出
        """
        video_path = Path(video_path).resolve()
        if not video_path.exists():
            raise FileNotFoundError(f"视频文件不存在: {video_path}")
        
        # 如果未指定输出路径，创建临时文件
        if output_path is None:
            temp_dir = tempfile.gettempdir()
            output_path = os.path.join(temp_dir, f"extracted_audio_{video_path.stem}.wav")
        
        output_path = Path(output_path).resolve()
        
        # 构建FFmpeg命令
        cmd = [
            self.ffmpeg_path,
            '-i', str(video_path),
            '-vn',  # 只处理音频
            '-acodec', 'pcm_s16le',  # PCM编码，16位
            '-ar', str(sample_rate),  # 采样率
            '-ac', str(channels),  # 声道数
            '-y',  # 覆盖输出文件
            str(output_path)
        ]
        
        logger.info(f"正在从视频提取音频: {video_path} -> {output_path}")
        logger.info(f"执行命令: {' '.join(cmd)}")
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=False
            )
            
            if result.returncode != 0:
                error_msg = f"音频提取失败: {result.stderr}"
                logger.error(error_msg)
                raise RuntimeError(error_msg)
            
            if not output_path.exists():
                raise RuntimeError(f"音频提取失败，输出文件不存在: {output_path}")
            
            logger.info(f"音频提取成功: {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.exception(f"音频提取过程中发生错误: {e}")
            raise
    
    def convert_audio_format(
        self,
        input_path: str,
        output_path: Optional[str] = None,
        sample_rate: int = 16000,
        channels: int = 1
    ) -> str:
        """
        转换音频格式为WAV（Whisper要求的格式）
        
        Args:
            input_path: 输入音频文件路径
            output_path: 输出音频文件路径，如为None则生成临时文件
            sample_rate: 采样率，默认16kHz
            channels: 声道数，默认1
            
        Returns:
            转换后的音频文件路径
        """
        input_path = Path(input_path).resolve()
        if not input_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {input_path}")
        
        # 检查是否已经是需要的格式
        if (input_path.suffix.lower() == '.wav' and 
            sample_rate == 16000 and 
            channels == 1):
            return str(input_path)
        
        # 如果未指定输出路径，创建临时文件
        if output_path is None:
            temp_dir = tempfile.gettempdir()
            output_path = os.path.join(temp_dir, f"converted_audio_{input_path.stem}.wav")
        
        output_path = Path(output_path).resolve()
        
        # 构建FFmpeg命令
        cmd = [
            self.ffmpeg_path,
            '-i', str(input_path),
            '-acodec', 'pcm_s16le',
            '-ar', str(sample_rate),
            '-ac', str(channels),
            '-y',
            str(output_path)
        ]
        
        logger.info(f"正在转换音频: {input_path} -> {output_path}")
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=False
            )
            
            if result.returncode != 0:
                error_msg = f"音频转换失败: {result.stderr}"
                logger.error(error_msg)
                raise RuntimeError(error_msg)
            
            logger.info(f"音频转换成功: {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.exception(f"音频转换过程中发生错误: {e}")
            raise
    
    def get_audio_duration(self, audio_path: str) -> float:
        """
        获取音频文件时长（秒）
        
        Args:
            audio_path: 音频文件路径
            
        Returns:
            音频时长（秒）
        """
        audio_path = Path(audio_path).resolve()
        if not audio_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {audio_path}")
        
        # 使用ffprobe获取时长
        ffprobe_path = self.ffmpeg_path.replace('ffmpeg', 'ffprobe')
        cmd = [
            ffprobe_path,
            '-v', 'error',
            '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1',
            str(audio_path)
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=False
            )
            
            if result.returncode == 0:
                duration = float(result.stdout.strip())
                return duration
            else:
                logger.warning(f"获取音频时长失败: {result.stderr}")
                return 0.0
                
        except Exception as e:
            logger.exception(f"获取音频时长时发生错误: {e}")
            return 0.0
    
    def process_media_file(
        self,
        media_path: str,
        temp_output: bool = True
    ) -> Tuple[str, bool]:
        """
        处理媒体文件（视频或音频），转换为Whisper可接受的WAV格式
        
        Args:
            media_path: 媒体文件路径
            temp_output: 是否使用临时文件输出
            
        Returns:
            (处理后的音频文件路径, 是否为临时文件)
        """
        media_path = Path(media_path).resolve()
        
        if not media_path.exists():
            raise FileNotFoundError(f"媒体文件不存在: {media_path}")
        
        if not self.is_supported_format(str(media_path)):
            raise ValueError(f"不支持的文件格式: {media_path.suffix}")
        
        is_video = self.is_video_file(str(media_path))
        is_temp = temp_output
        
        if is_video:
            # 从视频提取音频
            audio_path = self.extract_audio_from_video(str(media_path))
        else:
            # 转换音频格式
            audio_path = self.convert_audio_format(str(media_path))
        
        return audio_path, is_temp
    
    def cleanup_temp_file(self, file_path: str):
        """
        清理临时文件
        
        Args:
            file_path: 文件路径
        """
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"已清理临时文件: {file_path}")
        except Exception as e:
            logger.warning(f"清理临时文件失败: {file_path}, 错误: {e}")
