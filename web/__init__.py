# Web版音视频转字幕工具
from .server import app
from .config import settings
from .tasks import TaskManager, ProcessingTask

__all__ = ['app', 'settings', 'TaskManager', 'ProcessingTask']
