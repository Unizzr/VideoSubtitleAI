"""
任务管理模块
管理处理任务的状态、进度和并发
"""
import asyncio
import uuid
import json
import time
import logging
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
from enum import Enum

from .config import settings


logger = logging.getLogger(__name__)


class TaskStatus(str, Enum):
    PENDING = "pending"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ProcessingStage(str, Enum):
    UPLOADED = "uploaded"
    EXTRACTING_AUDIO = "extracting_audio"
    DETECTING_LANGUAGE = "detecting_language"
    RECOGNIZING_SPEECH = "recognizing_speech"
    TRANSLATING = "translating"
    GENERATING_SUBTITLES = "generating_subtitles"
    EXPORTING = "exporting"
    EMBEDDING = "embedding"
    COMPLETED = "completed"


@dataclass
class TaskProgress:
    stage: ProcessingStage = ProcessingStage.UPLOADED
    stage_name: str = "已上传"
    progress: float = 0.0
    message: str = ""
    logs: List[str] = field(default_factory=list)
    current_file: str = ""
    total_files: int = 1
    processed_files: int = 0
    
    def add_log(self, message: str, level: str = "info"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.logs.append(f"[{timestamp}] [{level.upper()}] {message}")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "stage": self.stage.value if hasattr(self.stage, 'value') else self.stage,
            "stage_name": self.stage_name,
            "progress": self.progress,
            "message": self.message,
            "logs": self.logs[-100:],
            "current_file": self.current_file,
            "total_files": self.total_files,
            "processed_files": self.processed_files,
        }


@dataclass
class ProcessingTask:
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: TaskStatus = TaskStatus.PENDING
    progress: TaskProgress = field(default_factory=TaskProgress)
    
    input_files: List[str] = field(default_factory=list)
    output_files: Dict[str, str] = field(default_factory=dict)
    
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    options: Dict[str, Any] = field(default_factory=dict)
    
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    _cancel_requested: bool = False
    _task: Optional[asyncio.Task] = None
    
    @property
    def duration(self) -> float:
        if self.started_at is None:
            return 0.0
        end_time = self.completed_at or datetime.now()
        return (end_time - self.started_at).total_seconds()
    
    @property
    def is_running(self) -> bool:
        return self.status in [TaskStatus.PROCESSING, TaskStatus.QUEUED]
    
    @property
    def is_finished(self) -> bool:
        return self.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]
    
    def request_cancel(self):
        self._cancel_requested = True
        if self._task:
            self._task.cancel()
    
    def update_progress(
        self, 
        stage: ProcessingStage, 
        stage_name: str, 
        progress: float, 
        message: str = ""
    ):
        self.progress.stage = stage
        self.progress.stage_name = stage_name
        self.progress.progress = min(100.0, max(0.0, progress))
        self.progress.message = message
        if message:
            self.progress.add_log(message)
    
    def add_log(self, message: str, level: str = "info"):
        self.progress.add_log(message, level)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "status": self.status.value if hasattr(self.status, 'value') else self.status,
            "progress": self.progress.to_dict(),
            "input_files": self.input_files,
            "output_files": self.output_files,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration": self.duration,
            "options": self.options,
            "result": self.result,
            "error": self.error,
            "is_running": self.is_running,
            "is_finished": self.is_finished,
        }


class TaskManager:
    _instance: Optional['TaskManager'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self.tasks: Dict[str, ProcessingTask] = {}
        self.active_tasks: int = 0
        self._lock = asyncio.Lock()
        self._initialized = True
        
        logger.info("TaskManager initialized")
    
    def create_task(
        self,
        input_files: List[str],
        options: Dict[str, Any] = None,
        metadata: Dict[str, Any] = None,
    ) -> ProcessingTask:
        task = ProcessingTask(
            input_files=input_files,
            options=options or {},
            metadata=metadata or {},
        )
        
        self.tasks[task.task_id] = task
        logger.info(f"Created task: {task.task_id}")
        return task
    
    def get_task(self, task_id: str) -> Optional[ProcessingTask]:
        return self.tasks.get(task_id)
    
    def get_all_tasks(self) -> List[ProcessingTask]:
        return list(self.tasks.values())
    
    def get_running_tasks(self) -> List[ProcessingTask]:
        return [t for t in self.tasks.values() if t.is_running]
    
    def get_finished_tasks(self) -> List[ProcessingTask]:
        return [t for t in self.tasks.values() if t.is_finished]
    
    async def start_task(
        self,
        task_id: str,
        processor: Callable[[ProcessingTask], Any],
    ) -> ProcessingTask:
        task = self.get_task(task_id)
        if not task:
            raise ValueError(f"Task not found: {task_id}")
        
        if task.is_running:
            raise RuntimeError(f"Task is already running: {task_id}")
        
        while self.active_tasks >= settings.MAX_CONCURRENT_TASKS:
            await asyncio.sleep(1)
        
        async with self._lock:
            task.status = TaskStatus.PROCESSING
            task.started_at = datetime.now()
            task.update_progress(
                ProcessingStage.EXTRACTING_AUDIO,
                "开始处理",
                0.0,
                "任务已启动"
            )
            self.active_tasks += 1
        
        try:
            result = await processor(task)
            async with self._lock:
                task.status = TaskStatus.COMPLETED
                task.completed_at = datetime.now()
                task.result = result
                task.update_progress(
                    ProcessingStage.COMPLETED,
                    "处理完成",
                    100.0,
                    "所有处理完成"
                )
            
            logger.info(f"Task completed: {task_id}")
            
        except asyncio.CancelledError:
            async with self._lock:
                task.status = TaskStatus.CANCELLED
                task.completed_at = datetime.now()
                task.add_log("任务已取消", "warning")
            logger.info(f"Task cancelled: {task_id}")
            
        except Exception as e:
            async with self._lock:
                task.status = TaskStatus.FAILED
                task.completed_at = datetime.now()
                task.error = str(e)
                task.add_log(f"处理失败: {e}", "error")
            logger.error(f"Task failed: {task_id}, error: {e}")
            
        finally:
            async with self._lock:
                self.active_tasks -= 1
        
        return task
    
    def cancel_task(self, task_id: str) -> bool:
        task = self.get_task(task_id)
        if not task or not task.is_running:
            return False
        
        task.request_cancel()
        return True
    
    def remove_task(self, task_id: str) -> bool:
        task = self.get_task(task_id)
        if not task:
            return False
        
        if task.is_running:
            return False
        
        self.tasks.pop(task_id, None)
        return True
    
    def cleanup_old_tasks(self, max_age_hours: int = 24):
        cutoff = datetime.now().timestamp() - (max_age_hours * 3600)
        to_remove = []
        
        for task_id, task in self.tasks.items():
            if task.is_finished and task.completed_at:
                if task.completed_at.timestamp() < cutoff:
                    to_remove.append(task_id)
        
        for task_id in to_remove:
            self.tasks.pop(task_id, None)
        
        logger.info(f"Cleaned up {len(to_remove)} old tasks")


# 全局任务管理器实例
task_manager = TaskManager()
