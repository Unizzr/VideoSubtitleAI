"""
VideoSubtitleAI Web 版配置管理
"""
import os
import sys
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Optional

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


@dataclass
class Settings:
    BASE_DIR: Path = PROJECT_ROOT
    
    UPLOAD_DIR: Path = PROJECT_ROOT / "web_uploads"
    OUTPUT_DIR: Path = PROJECT_ROOT / "web_outputs"
    TEMP_DIR: Path = PROJECT_ROOT / "web_temp"
    LOG_DIR: Path = PROJECT_ROOT / "web_logs"
    
    SUPPORTED_AUDIO_FORMATS: List[str] = field(default_factory=lambda: [
        ".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg", ".wma"
    ])
    
    SUPPORTED_VIDEO_FORMATS: List[str] = field(default_factory=lambda: [
        ".mp4", ".mov", ".avi", ".mkv", ".flv", ".wmv", ".webm", ".m4v"
    ])
    
    MAX_FILE_SIZE: int = 500 * 1024 * 1024
    
    MAX_CONCURRENT_TASKS: int = 1
    
    WS_PING_INTERVAL: int = 30
    
    CORS_ORIGINS: List[str] = field(default_factory=lambda: [
        "http://localhost",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ])
    
    DEFAULT_MODEL: str = "base"
    
    AVAILABLE_MODELS: List[str] = field(default_factory=lambda: [
        "tiny", "base", "small", "medium", "large", "large-v2", "large-v3"
    ])
    
    DEFAULT_LANGUAGE: str = "auto"
    
    AVAILABLE_LANGUAGES: List[dict] = field(default_factory=lambda: [
        {"code": "auto", "name": "自动检测"},
        {"code": "zh", "name": "中文"},
        {"code": "en", "name": "英文"},
        {"code": "ja", "name": "日文"},
        {"code": "ko", "name": "韩文"},
    ])
    
    DEFAULT_EXPORT_FORMATS: List[str] = field(default_factory=lambda: ["srt"])
    
    AVAILABLE_EXPORT_FORMATS: List[dict] = field(default_factory=lambda: [
        {"code": "srt", "name": "SRT", "description": "最通用的字幕格式"},
        {"code": "ass", "name": "ASS", "description": "支持丰富的样式定义"},
        {"code": "vtt", "name": "VTT", "description": "Web视频文本轨道"},
    ])
    
    def __post_init__(self):
        self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        self.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        self.TEMP_DIR.mkdir(parents=True, exist_ok=True)
        self.LOG_DIR.mkdir(parents=True, exist_ok=True)
    
    def __getattr__(self, name):
        """
        向后兼容的属性别名
        支持旧代码中使用的属性名
        """
        aliases = {
            'VIDEO_FORMATS': 'SUPPORTED_VIDEO_FORMATS',
            'AUDIO_FORMATS': 'SUPPORTED_AUDIO_FORMATS',
            'MAX_FILE_SIZE_MB': None,
        }
        
        if name in aliases:
            actual_name = aliases[name]
            if actual_name is None:
                if name == 'MAX_FILE_SIZE_MB':
                    return self.MAX_FILE_SIZE // (1024 * 1024)
            return getattr(self, actual_name)
        
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")
    
    @property
    def VIDEO_FORMATS(self):
        """兼容别名: 支持视频格式"""
        return self.SUPPORTED_VIDEO_FORMATS
    
    @property
    def AUDIO_FORMATS(self):
        """兼容别名: 支持音频格式"""
        return self.SUPPORTED_AUDIO_FORMATS
    
    @property
    def MAX_FILE_SIZE_MB(self):
        """兼容别名: 最大文件大小(MB)"""
        return self.MAX_FILE_SIZE // (1024 * 1024)
    
    def is_supported_format(self, file_extension: str) -> bool:
        ext = file_extension.lower()
        return ext in self.SUPPORTED_AUDIO_FORMATS or ext in self.SUPPORTED_VIDEO_FORMATS
    
    def is_audio_format(self, file_extension: str) -> bool:
        return file_extension.lower() in self.SUPPORTED_AUDIO_FORMATS
    
    def is_video_format(self, file_extension: str) -> bool:
        return file_extension.lower() in self.SUPPORTED_VIDEO_FORMATS


settings = Settings()
