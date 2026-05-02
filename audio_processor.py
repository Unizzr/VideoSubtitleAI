"""
音频处理模块
支持从MP4、MOV、AVI等视频文件中提取音频，以及处理MP3、WAV等音频文件
改进版：增强FFmpeg查找逻辑，提供更友好的错误信息和解决方案
"""

import os
import sys
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import Optional, Tuple, List
import logging

logger = logging.getLogger(__name__)


class FFmpegNotFoundError(Exception):
    """FFmpeg未找到错误"""
    
    def __init__(self, message: str, solutions: List[str] = None):
        super().__init__(message)
        self.solutions = solutions or []
    
    def get_detailed_message(self) -> str:
        """获取详细的错误信息"""
        msg = str(self)
        if self.solutions:
            msg += "\n\n解决方案:\n"
            for i, solution in enumerate(self.solutions, 1):
                msg += f"  {i}. {solution}\n"
        return msg


class FFmpegError(Exception):
    """FFmpeg执行错误"""
    
    def __init__(self, command: List[str], return_code: int, stderr: str):
        self.command = command
        self.return_code = return_code
        self.stderr = stderr
        super().__init__(f"FFmpeg执行失败 (返回码: {return_code})")


class AudioProcessor:
    """
    音频处理器类
    负责音视频格式转换和音频提取
    """
    
    # 支持的视频格式
    SUPPORTED_VIDEO_FORMATS = {'.mp4', '.mov', '.avi', '.mkv', '.flv', '.wmv', '.webm', '.m4v', '.mpeg', '.mpg', '.3gp'}
    # 支持的音频格式
    SUPPORTED_AUDIO_FORMATS = {'.mp3', '.wav', '.m4a', '.flac', '.aac', '.ogg', '.wma', '.opus', '.amr'}
    
    # FFmpeg详细安装指南
    FFMPEG_INSTALL_GUIDE = {
        'windows': [
            "方法1: 使用 winget 安装 (推荐)",
            "   以管理员身份打开 PowerShell，运行:",
            "   winget install Gyan.FFmpeg",
            "",
            "方法2: 使用 Chocolatey 安装",
            "   choco install ffmpeg",
            "",
            "方法3: 手动安装",
            "   1. 访问 https://www.gyan.dev/ffmpeg/builds/",
            "   2. 下载 'ffmpeg-release-full.7z'",
            "   3. 解压到 C:\\ffmpeg",
            "   4. 将 C:\\ffmpeg\\bin 添加到系统 PATH 环境变量",
            "",
            "安装后需要重启命令行/IDE才能生效！"
        ],
        'macos': [
            "方法1: 使用 Homebrew 安装 (推荐)",
            "   brew install ffmpeg",
            "",
            "方法2: 使用 MacPorts 安装",
            "   sudo port install ffmpeg",
            "",
            "方法3: 手动安装",
            "   从 https://evermeet.cx/ffmpeg/ 下载并安装"
        ],
        'linux': [
            "Ubuntu/Debian:",
            "   sudo apt update",
            "   sudo apt install ffmpeg",
            "",
            "Fedora/RHEL:",
            "   sudo dnf install ffmpeg",
            "",
            "Arch Linux:",
            "   sudo pacman -S ffmpeg"
        ]
    }
    
    def __init__(self, ffmpeg_path: Optional[str] = None, auto_download: bool = False):
        """
        初始化音频处理器
        
        Args:
            ffmpeg_path: FFmpeg可执行文件路径，如为None则尝试从PATH中查找
            auto_download: 是否自动下载FFmpeg（预留功能）
        """
        self.ffmpeg_path = None
        self.ffprobe_path = None
        self._ffmpeg_version = None
        
        # 尝试查找 FFmpeg
        if ffmpeg_path:
            # 用户指定了路径
            self.ffmpeg_path = self._validate_ffmpeg_path(ffmpeg_path)
            if not self.ffmpeg_path:
                raise FFmpegNotFoundError(
                    f"指定的FFmpeg路径无效: {ffmpeg_path}",
                    self._get_install_solutions()
                )
        else:
            # 自动查找
            self.ffmpeg_path = self._find_ffmpeg()
            if not self.ffmpeg_path:
                raise FFmpegNotFoundError(
                    "未找到FFmpeg！FFmpeg是音视频处理必需的工具。",
                    self._get_install_solutions()
                )
        
        # 查找 ffprobe
        self.ffprobe_path = self._find_ffprobe()
        
        # 验证 FFmpeg 是否可用
        self._validate_ffmpeg()
        
        logger.info(f"FFmpeg初始化成功: {self.ffmpeg_path}")
        logger.info(f"FFmpeg版本: {self._ffmpeg_version}")
    
    def _get_platform(self) -> str:
        """
        获取当前平台
        
        Returns:
            'windows', 'macos', 或 'linux'
        """
        if sys.platform == 'win32':
            return 'windows'
        elif sys.platform == 'darwin':
            return 'macos'
        else:
            return 'linux'
    
    def _get_install_solutions(self) -> List[str]:
        """
        获取安装解决方案列表
        
        Returns:
            解决方案列表
        """
        platform = self._get_platform()
        return self.FFMPEG_INSTALL_GUIDE.get(platform, [])
    
    def _validate_ffmpeg_path(self, path: str) -> Optional[str]:
        """
        验证 FFmpeg 路径
        
        Args:
            path: FFmpeg 可执行文件或目录路径
            
        Returns:
            验证后的完整路径或 None
        """
        path = Path(path).resolve()
        
        if path.is_file():
            # 是文件路径
            if path.name.lower() in ['ffmpeg', 'ffmpeg.exe']:
                if self._test_ffmpeg_executable(str(path)):
                    return str(path)
        elif path.is_dir():
            # 是目录路径
            ffmpeg_exe = 'ffmpeg.exe' if sys.platform == 'win32' else 'ffmpeg'
            candidate = path / ffmpeg_exe
            if candidate.exists() and self._test_ffmpeg_executable(str(candidate)):
                return str(candidate)
        
        return None
    
    def _test_ffmpeg_executable(self, path: str) -> bool:
        """
        测试 FFmpeg 可执行文件是否可用
        
        Args:
            path: FFmpeg 可执行文件路径
            
        Returns:
            是否可用
        """
        try:
            result = subprocess.run(
                [path, '-version'],
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0
        except (subprocess.SubprocessError, FileNotFoundError, OSError):
            return False
    
    def _find_ffmpeg(self) -> Optional[str]:
        """
        在系统中查找FFmpeg可执行文件
        
        查找顺序：
        1. 环境变量 FFMPEG_PATH, FFMPEG_BIN, FFMPEG
        2. 常见的FFmpeg安装位置
        3. 系统PATH环境变量
        4. 项目目录下的 ffmpeg 文件夹
        
        Returns:
            FFmpeg路径或None
        """
        ffmpeg_exe = 'ffmpeg.exe' if sys.platform == 'win32' else 'ffmpeg'
        
        logger.info("正在查找FFmpeg...")
        
        # 1. 检查环境变量
        env_paths = [
            os.environ.get('FFMPEG_PATH'),
            os.environ.get('FFMPEG_BIN'),
            os.environ.get('FFMPEG'),
        ]
        
        for env_path in env_paths:
            if env_path:
                validated = self._validate_ffmpeg_path(env_path)
                if validated:
                    logger.info(f"从环境变量找到FFmpeg: {validated}")
                    return validated
        
        # 2. 检查常见的FFmpeg安装位置
        common_locations = self._get_common_locations()
        
        for location in common_locations:
            if location and os.path.exists(location):
                validated = self._validate_ffmpeg_path(location)
                if validated:
                    logger.info(f"从常见位置找到FFmpeg: {validated}")
                    return validated
        
        # 3. 检查项目目录下的 ffmpeg 文件夹
        project_ffmpeg = Path(__file__).parent / 'ffmpeg'
        if project_ffmpeg.exists():
            validated = self._validate_ffmpeg_path(str(project_ffmpeg))
            if validated:
                logger.info(f"从项目目录找到FFmpeg: {validated}")
                return validated
        
        # 4. 检查系统PATH环境变量
        path_dirs = os.environ.get('PATH', '').split(os.pathsep)
        
        for path_dir in path_dirs:
            if not path_dir:
                continue
            try:
                path_dir = Path(path_dir).resolve()
                if path_dir.exists():
                    ffmpeg_file = path_dir / ffmpeg_exe
                    if ffmpeg_file.exists():
                        if self._test_ffmpeg_executable(str(ffmpeg_file)):
                            logger.info(f"从系统PATH找到FFmpeg: {ffmpeg_file}")
                            return str(ffmpeg_file)
            except Exception:
                continue
        
        # 5. 尝试使用 shutil.which
        which_result = shutil.which('ffmpeg')
        if which_result:
            if self._test_ffmpeg_executable(which_result):
                logger.info(f"从shutil.which找到FFmpeg: {which_result}")
                return which_result
        
        logger.warning("未找到FFmpeg")
        return None
    
    def _get_common_locations(self) -> List[str]:
        """
        获取常见的FFmpeg安装位置
        
        Returns:
            路径列表
        """
        locations = []
        
        if sys.platform == 'win32':
            # Windows 常见位置
            user_profile = os.environ.get('USERPROFILE', '')
            local_app_data = os.environ.get('LOCALAPPDATA', '')
            program_files = os.environ.get('PROGRAMFILES', '')
            program_files_x86 = os.environ.get('PROGRAMFILES(X86)', '')
            
            locations.extend([
                r'C:\ffmpeg\bin',
                r'C:\ffmpeg',
                os.path.join(program_files, 'ffmpeg', 'bin'),
                os.path.join(program_files, 'ffmpeg'),
                os.path.join(program_files_x86, 'ffmpeg', 'bin'),
                os.path.join(program_files_x86, 'ffmpeg'),
                os.path.join(local_app_data, 'ffmpeg', 'bin'),
                os.path.join(local_app_data, 'ffmpeg'),
                os.path.join(user_profile, 'ffmpeg', 'bin'),
                os.path.join(user_profile, 'ffmpeg'),
                os.path.join(user_profile, 'scoop', 'shims'),
                os.path.join(user_profile, 'scoop', 'apps', 'ffmpeg', 'current', 'bin'),
                r'C:\ProgramData\chocolatey\bin',
                r'C:\tools\ffmpeg\bin',
                r'C:\tools\ffmpeg',
            ])
            
            # WinGet 包位置
            winget_packages = os.path.join(local_app_data, 'Microsoft', 'WinGet', 'Packages')
            if os.path.exists(winget_packages):
                try:
                    for item in os.listdir(winget_packages):
                        item_path = os.path.join(winget_packages, item)
                        if os.path.isdir(item_path) and 'ffmpeg' in item.lower():
                            locations.append(item_path)
                            # 也检查子目录
                            for root, dirs, files in os.walk(item_path):
                                if 'bin' in dirs:
                                    locations.append(os.path.join(root, 'bin'))
                except Exception:
                    pass
        
        elif sys.platform == 'darwin':
            # macOS 常见位置
            locations.extend([
                '/usr/local/bin',
                '/usr/local/ffmpeg/bin',
                '/opt/homebrew/bin',
                '/opt/homebrew/ffmpeg/bin',
                '/Applications/ffmpeg',
                os.path.expanduser('~/Applications/ffmpeg'),
            ])
        
        else:
            # Linux 常见位置
            locations.extend([
                '/usr/bin',
                '/usr/local/bin',
                '/opt/ffmpeg/bin',
                '/snap/bin',
            ])
        
        return locations
    
    def _find_ffprobe(self) -> Optional[str]:
        """
        查找 ffprobe 工具
        
        Returns:
            ffprobe路径或None
        """
        if not self.ffmpeg_path:
            return None
        
        ffprobe_exe = 'ffprobe.exe' if sys.platform == 'win32' else 'ffprobe'
        
        # 首先在 FFmpeg 同一目录查找
        ffmpeg_dir = Path(self.ffmpeg_path).parent
        ffprobe_candidate = ffmpeg_dir / ffprobe_exe
        
        if ffprobe_candidate.exists():
            try:
                result = subprocess.run(
                    [str(ffprobe_candidate), '-version'],
                    capture_output=True,
                    text=True,
                    timeout=5
                )
                if result.returncode == 0:
                    return str(ffprobe_candidate)
            except Exception:
                pass
        
        # 在系统 PATH 中查找
        which_result = shutil.which('ffprobe')
        if which_result:
            return which_result
        
        return None
    
    def _validate_ffmpeg(self):
        """
        验证 FFmpeg 是否可用并获取版本信息
        """
        try:
            result = subprocess.run(
                [self.ffmpeg_path, '-version'],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                # 解析版本信息
                first_line = result.stdout.split('\n')[0] if result.stdout else ''
                # 典型输出: "ffmpeg version 6.0-full_build-www.gyan.dev Copyright (c) 2000-2023 the FFmpeg developers"
                import re
                version_match = re.search(r'ffmpeg version (\S+)', first_line, re.IGNORECASE)
                if version_match:
                    self._ffmpeg_version = version_match.group(1)
                else:
                    self._ffmpeg_version = 'unknown'
            else:
                raise FFmpegError(
                    [self.ffmpeg_path, '-version'],
                    result.returncode,
                    result.stderr
                )
                
        except subprocess.TimeoutExpired:
            raise FFmpegNotFoundError(
                "FFmpeg响应超时",
                ["请检查FFmpeg是否正确安装", "尝试重新安装FFmpeg"]
            )
        except FileNotFoundError as e:
            raise FFmpegNotFoundError(
                f"FFmpeg可执行文件不存在: {self.ffmpeg_path}",
                self._get_install_solutions()
            ) from e
        except OSError as e:
            if 'WinError 2' in str(e) or 'The system cannot find the file specified' in str(e):
                raise FFmpegNotFoundError(
                    f"无法执行FFmpeg: {e}\n路径: {self.ffmpeg_path}",
                    self._get_install_solutions()
                ) from e
            else:
                raise
    
    def get_ffmpeg_info(self) -> dict:
        """
        获取 FFmpeg 信息
        
        Returns:
            包含FFmpeg信息的字典
        """
        return {
            'ffmpeg_path': self.ffmpeg_path,
            'ffprobe_path': self.ffprobe_path,
            'version': self._ffmpeg_version,
            'platform': self._get_platform(),
        }
    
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
    
    def _run_ffmpeg_command(
        self,
        cmd: List[str],
        description: str = "执行FFmpeg命令",
        timeout: Optional[int] = None,
    ) -> Tuple[int, str, str]:
        """
        执行 FFmpeg 命令
        
        Args:
            cmd: 命令参数列表
            description: 命令描述（用于错误信息）
            timeout: 超时时间（秒）
            
        Returns:
            (返回码, 标准输出, 标准错误)
        """
        cmd = [self.ffmpeg_path] + cmd
        
        logger.debug(f"执行FFmpeg命令: {' '.join(cmd)}")
        
        try:
            # 使用 startupinfo 隐藏 Windows 控制台窗口
            startupinfo = None
            if sys.platform == 'win32':
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                startupinfo.wShowWindow = subprocess.SW_HIDE
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                startupinfo=startupinfo,
            )
            
            if result.returncode != 0:
                logger.error(f"FFmpeg命令失败: {description}")
                logger.error(f"命令: {' '.join(cmd)}")
                logger.error(f"错误输出: {result.stderr}")
                
                raise FFmpegError(cmd, result.returncode, result.stderr)
            
            return result.returncode, result.stdout, result.stderr
            
        except FileNotFoundError as e:
            raise FFmpegNotFoundError(
                f"执行FFmpeg时找不到文件: {e}\n命令: {' '.join(cmd)}",
                self._get_install_solutions()
            ) from e
        except OSError as e:
            if 'WinError 2' in str(e) or 'The system cannot find the file specified' in str(e):
                raise FFmpegNotFoundError(
                    f"无法执行FFmpeg: {e}\n"
                    f"FFmpeg路径: {self.ffmpeg_path}\n"
                    f"命令: {' '.join(cmd)}",
                    self._get_install_solutions()
                ) from e
            else:
                raise
        except subprocess.TimeoutExpired:
            logger.error(f"FFmpeg命令超时: {description}")
            raise RuntimeError(f"FFmpeg命令超时: {description}")
    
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
        """
        video_path = Path(video_path).resolve()
        if not video_path.exists():
            raise FileNotFoundError(f"视频文件不存在: {video_path}")
        
        # 如果未指定输出路径，创建临时文件
        if output_path is None:
            temp_dir = tempfile.gettempdir()
            output_path = os.path.join(temp_dir, f"extracted_audio_{video_path.stem}.wav")
        
        output_path = Path(output_path).resolve()
        
        logger.info(f"正在从视频提取音频: {video_path.name} -> {output_path.name}")
        
        # 构建FFmpeg命令
        # -vn: 不处理视频
        # -acodec pcm_s16le: PCM 16位小端编码
        # -ar: 采样率
        # -ac: 声道数
        # -y: 覆盖输出文件
        cmd = [
            '-i', str(video_path),
            '-vn',
            '-acodec', 'pcm_s16le',
            '-ar', str(sample_rate),
            '-ac', str(channels),
            '-y',
            str(output_path)
        ]
        
        try:
            self._run_ffmpeg_command(cmd, f"提取音频: {video_path.name}")
            
            if not output_path.exists():
                raise RuntimeError(f"音频提取失败，输出文件不存在: {output_path}")
            
            logger.info(f"音频提取成功: {output_path}")
            return str(output_path)
            
        except FFmpegError as e:
            logger.error(f"音频提取失败: {e}")
            raise RuntimeError(f"音频提取失败: {e.stderr}") from e
    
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
            logger.info(f"音频已是所需格式，跳过转换: {input_path}")
            return str(input_path)
        
        # 如果未指定输出路径，创建临时文件
        if output_path is None:
            temp_dir = tempfile.gettempdir()
            output_path = os.path.join(temp_dir, f"converted_audio_{input_path.stem}.wav")
        
        output_path = Path(output_path).resolve()
        
        logger.info(f"正在转换音频: {input_path.name} -> {output_path.name}")
        
        # 构建FFmpeg命令
        cmd = [
            '-i', str(input_path),
            '-acodec', 'pcm_s16le',
            '-ar', str(sample_rate),
            '-ac', str(channels),
            '-y',
            str(output_path)
        ]
        
        try:
            self._run_ffmpeg_command(cmd, f"转换音频: {input_path.name}")
            
            logger.info(f"音频转换成功: {output_path}")
            return str(output_path)
            
        except FFmpegError as e:
            logger.error(f"音频转换失败: {e}")
            raise RuntimeError(f"音频转换失败: {e.stderr}") from e
    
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
        
        # 优先使用 ffprobe
        if self.ffprobe_path:
            try:
                cmd = [
                    self.ffprobe_path,
                    '-v', 'error',
                    '-show_entries', 'format=duration',
                    '-of', 'default=noprint_wrappers=1:nokey=1',
                    str(audio_path)
                ]
                
                # 使用 startupinfo 隐藏 Windows 控制台窗口
                startupinfo = None
                if sys.platform == 'win32':
                    startupinfo = subprocess.STARTUPINFO()
                    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                    startupinfo.wShowWindow = subprocess.SW_HIDE
                
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=10,
                    startupinfo=startupinfo,
                )
                
                if result.returncode == 0:
                    duration_str = result.stdout.strip()
                    if duration_str:
                        return float(duration_str)
            except Exception as e:
                logger.warning(f"使用ffprobe获取时长失败: {e}，将使用备用方法")
        
        # 备用方法：使用 ffmpeg 解析
        try:
            cmd = [
                '-i', str(audio_path),
                '-f', 'null',
                '-'
            ]
            
            _, _, stderr = self._run_ffmpeg_command(cmd, f"获取音频时长: {audio_path.name}")
            
            # 解析输出中的 Duration
            import re
            match = re.search(r'Duration:\s*(\d{2}):(\d{2}):(\d{2})\.(\d+)', stderr)
            if match:
                hours = int(match.group(1))
                minutes = int(match.group(2))
                seconds = int(match.group(3))
                milliseconds = int(match.group(4))
                
                total_seconds = hours * 3600 + minutes * 60 + seconds + milliseconds / 100.0
                return total_seconds
                
        except Exception as e:
            logger.error(f"获取音频时长失败: {e}")
            return 0.0
        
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
            raise ValueError(
                f"不支持的文件格式: {media_path.suffix}\n"
                f"支持的视频格式: {', '.join(sorted(self.SUPPORTED_VIDEO_FORMATS))}\n"
                f"支持的音频格式: {', '.join(sorted(self.SUPPORTED_AUDIO_FORMATS))}"
            )
        
        is_video = self.is_video_file(str(media_path))
        is_temp = temp_output
        
        logger.info(f"处理媒体文件: {media_path.name}")
        logger.info(f"文件类型: {'视频' if is_video else '音频'}")
        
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
    
    def get_media_info(self, media_path: str) -> dict:
        """
        获取媒体文件信息
        
        Args:
            media_path: 媒体文件路径
            
        Returns:
            包含媒体信息的字典
        """
        media_path = Path(media_path).resolve()
        if not media_path.exists():
            raise FileNotFoundError(f"媒体文件不存在: {media_path}")
        
        info = {
            'path': str(media_path),
            'name': media_path.name,
            'extension': media_path.suffix.lower(),
            'is_video': self.is_video_file(str(media_path)),
            'is_audio': not self.is_video_file(str(media_path)) and self.is_supported_format(str(media_path)),
            'size_bytes': media_path.stat().st_size,
            'size_mb': round(media_path.stat().st_size / (1024 * 1024), 2),
        }
        
        # 尝试获取时长
        try:
            duration = self.get_audio_duration(str(media_path))
            info['duration_seconds'] = duration
            info['duration_formatted'] = self._format_duration(duration)
        except Exception:
            pass
        
        return info
    
    def _format_duration(self, seconds: float) -> str:
        """
        格式化时长
        
        Args:
            seconds: 秒数
            
        Returns:
            格式化的时长字符串
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        
        if hours > 0:
            return f"{hours}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes}:{secs:02d}"


# 便捷函数：检查FFmpeg是否可用
def check_ffmpeg_available() -> Tuple[bool, Optional[str]]:
    """
    检查FFmpeg是否可用
    
    Returns:
        (是否可用, 错误信息或None)
    """
    try:
        processor = AudioProcessor()
        return True, None
    except FFmpegNotFoundError as e:
        return False, e.get_detailed_message()
    except Exception as e:
        return False, str(e)
