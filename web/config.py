"""
Web版配置管理
"""
import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Settings:
    # 项目根目录
    BASE_DIR: Path = Path(__file__).parent.parent
    
    # 上传目录
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    
    # 输出目录
    OUTPUT_DIR: Path = BASE_DIR / "outputs"
    
    # 临时文件目录
    TEMP_DIR: Path = BASE_DIR / "temp"
    
    # 日志目录
    LOG_DIR: Path = BASE_DIR / "logs"
    
    # 支持的音频格式
    SUPPORTED_AUDIO_FORMATS: List[str] = field(default_factory=lambda: [
        ".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg", ".wma"
    ])
    
    # 支持的视频格式
    SUPPORTED_VIDEO_FORMATS: List[str] = field(default_factory=lambda: [
        ".mp4", ".mov", ".avi", ".mkv", ".flv", ".wmv", ".webm", ".m4v"
    ])
    
    # 最大文件大小 (500MB)
    MAX_FILE_SIZE: int = 500 * 1024 * 1024
    
    # 最大并发任务数
    MAX_CONCURRENT_TASKS: int = 2
    
    # WebSocket 心跳间隔
    WS_PING_INTERVAL: int = 30
    
    # CORS 允许的源
    CORS_ORIGINS: List[str] = field(default_factory=lambda: [
        "http://localhost",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ])
    
    # 默认 Whisper 模型
    DEFAULT_MODEL: str = "base"
    
    # 可用的模型列表
    AVAILABLE_MODELS: List[str] = field(default_factory=lambda: [
        "tiny", "base", "small", "medium", "large", "large-v2", "large-v3"
    ])
    
    # 默认语言
    DEFAULT_LANGUAGE: str = "auto"
    
    # 可用语言列表
    AVAILABLE_LANGUAGES: List[dict] = field(default_factory=lambda: [
        {"code": "auto", "name": "自动检测"},
        {"code": "zh", "name": "中文"},
        {"code": "en", "name": "英文"},
        {"code": "ja", "name": "日文"},
        {"code": "ko", "name": "韩文"},
        {"code": "fr", "name": "法文"},
        {"code": "de", "name": "德文"},
        {"code": "es", "name": "西班牙文"},
        {"code": "ru", "name": "俄文"},
        {"code": "pt", "name": "葡萄牙文"},
        {"code": "it", "name": "意大利文"},
    ])
    
    # 默认导出格式
    DEFAULT_EXPORT_FORMATS: List[str] = field(default_factory=lambda: ["srt"])
    
    # 可用导出格式
    AVAILABLE_EXPORT_FORMATS: List[dict] = field(default_factory=lambda: [
        {"code": "srt", "name": "SRT", "description": "最通用的字幕格式"},
        {"code": "ass", "name": "ASS", "description": "支持丰富的样式定义"},
        {"code": "vtt", "name": "VTT", "description": "Web视频文本轨道"},
    ])
    
    def __post_init__(self):
        # 创建必要的目录
        self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        self.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        self.TEMP_DIR.mkdir(parents=True, exist_ok=True)
        self.LOG_DIR.mkdir(parents=True, exist_ok=True)
    
    def is_supported_format(self, file_extension: str) -> bool:
        ext = file_extension.lower()
        return ext in self.SUPPORTED_AUDIO_FORMATS or ext in self.SUPPORTED_VIDEO_FORMATS
    
    def is_audio_format(self, file_extension: str) -> bool:
        return file_extension.lower() in self.SUPPORTED_AUDIO_FORMATS
    
    def is_video_format(self, file_extension: str) -> bool:
        return file_extension.lower() in self.SUPPORTED_VIDEO_FORMATS


# 全局配置实例
settings = Settings()
