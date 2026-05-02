"""
VideoSubtitleAI Web 版任务管理模块
"""
import sys
import uuid
import logging
import asyncio
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path
from threading import Lock

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


class TaskStatus(str, Enum):
    PENDING = "pending"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ProcessingStage(str, Enum):
    IDLE = "idle"
    UPLOADING = "uploading"
    EXTRACTING_AUDIO = "extracting_audio"
    LANGUAGE_DETECTION = "language_detection"
    RECOGNIZING_SPEECH = "recognizing_speech"
    TRANSLATING = "translating"
    GENERATING_SUBTITLES = "generating_subtitles"
    EXPORTING = "exporting"
    EMBEDDING = "embedding"
    COMPLETED = "completed"


STAGE_NAMES = {
    ProcessingStage.IDLE: "等待中",
    ProcessingStage.UPLOADING: "上传中",
    ProcessingStage.EXTRACTING_AUDIO: "提取音频",
    ProcessingStage.LANGUAGE_DETECTION: "语言检测",
    ProcessingStage.RECOGNIZING_SPEECH: "语音识别",
    ProcessingStage.TRANSLATING: "翻译中",
    ProcessingStage.GENERATING_SUBTITLES: "生成字幕",
    ProcessingStage.EXPORTING: "导出文件",
    ProcessingStage.EMBEDDING: "嵌入视频",
    ProcessingStage.COMPLETED: "已完成",
}


@dataclass
class TaskProgress:
    stage: ProcessingStage = ProcessingStage.IDLE
    progress: float = 0.0
    message: str = ""
    logs: List[str] = field(default_factory=list)
    total_files: int = 1
    processed_files: int = 0
    elapsed_seconds: float = 0.0
    
    @property
    def stage_name(self) -> str:
        return STAGE_NAMES.get(self.stage, "处理中")
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "stage": self.stage.value if isinstance(self.stage, Enum) else self.stage,
            "stage_name": self.stage_name,
            "progress": self.progress,
            "message": self.message,
            "logs": self.logs[-100:] if self.logs else [],
            "total_files": self.total_files,
            "processed_files": self.processed_files,
            "elapsed_seconds": self.elapsed_seconds,
        }


@dataclass
class ProcessingTask:
    task_id: str
    input_files: List[str] = field(default_factory=list)
    output_files: Dict[str, str] = field(default_factory=dict)
    status: TaskStatus = TaskStatus.PENDING
    progress: TaskProgress = field(default_factory=TaskProgress)
    options: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    _cancelled: bool = False
    
    @property
    def is_running(self) -> bool:
        return self.status in [TaskStatus.PROCESSING, TaskStatus.QUEUED]
    
    @property
    def is_finished(self) -> bool:
        return self.status in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]
    
    @property
    def is_cancelled(self) -> bool:
        return self._cancelled
    
    def cancel(self):
        self._cancelled = True
    
    def update_stage(self, stage: ProcessingStage, message: str = "", progress: float = None):
        self.progress.stage = stage
        if message:
            self.progress.message = message
        if progress is not None:
            self.progress.progress = progress
    
    def add_log(self, message: str, level: str = "INFO"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] [{level}] {message}"
        self.progress.logs.append(log_entry)
        print(log_entry)
    
    def mark_started(self):
        self.status = TaskStatus.PROCESSING
        self.started_at = datetime.now()
        self.add_log("任务开始处理", "INFO")
    
    def mark_completed(self, result: Dict[str, Any] = None):
        self.status = TaskStatus.COMPLETED
        self.completed_at = datetime.now()
        self.progress.progress = 100.0
        self.progress.stage = ProcessingStage.COMPLETED
        self.progress.message = "处理完成"
        self.result = result
        self.add_log("任务处理完成", "INFO")
    
    def mark_failed(self, error: str):
        self.status = TaskStatus.FAILED
        self.completed_at = datetime.now()
        self.error = error
        self.add_log(f"任务失败: {error}", "ERROR")
    
    def mark_cancelled(self):
        self.status = TaskStatus.CANCELLED
        self.completed_at = datetime.now()
        self.add_log("任务已取消", "INFO")
    
    @property
    def duration(self) -> float:
        if self.started_at is None:
            return 0.0
        if self.completed_at is not None:
            return (self.completed_at - self.started_at).total_seconds()
        return (datetime.now() - self.started_at).total_seconds()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "status": self.status.value if isinstance(self.status, Enum) else self.status,
            "progress": self.progress.to_dict() if self.progress else None,
            "input_files": self.input_files,
            "output_files": self.output_files,
            "metadata": self.metadata,
            "options": self.options,
            "result": self.result,
            "error": self.error,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "is_running": self.is_running,
            "is_finished": self.is_finished,
            "duration": self.duration,
        }


class TaskManager:
    _instance: Optional['TaskManager'] = None
    _lock: Lock = Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._tasks: Dict[str, ProcessingTask] = {}
        return cls._instance
    
    def create_task(self, input_files: List[str], metadata: Dict[str, Any] = None) -> ProcessingTask:
        task_id = str(uuid.uuid4())
        task = ProcessingTask(
            task_id=task_id,
            input_files=input_files,
            metadata=metadata or {},
        )
        self._tasks[task_id] = task
        print(f"[TaskManager] 创建任务: {task_id}")
        return task
    
    def get_task(self, task_id: str) -> Optional[ProcessingTask]:
        return self._tasks.get(task_id)
    
    def get_all_tasks(self) -> List[ProcessingTask]:
        return list(self._tasks.values())
    
    def get_running_tasks(self) -> List[ProcessingTask]:
        return [t for t in self._tasks.values() if t.is_running]
    
    def get_finished_tasks(self) -> List[ProcessingTask]:
        return [t for t in self._tasks.values() if t.is_finished]
    
    def cancel_task(self, task_id: str) -> bool:
        task = self.get_task(task_id)
        if task and task.is_running:
            task.cancel()
            print(f"[TaskManager] 任务取消请求已发送: {task_id}")
            return True
        return False
    
    def remove_task(self, task_id: str) -> bool:
        if task_id in self._tasks:
            del self._tasks[task_id]
            print(f"[TaskManager] 任务已移除: {task_id}")
            return True
        return False
    
    async def start_task(self, task_id: str, process_fn):
        task = self.get_task(task_id)
        if not task:
            return None
        
        task.mark_started()
        
        try:
            result = await process_fn(task)
            if task.is_cancelled:
                task.mark_cancelled()
            else:
                task.mark_completed(result)
            return result
        except asyncio.CancelledError:
            task.mark_cancelled()
            raise
        except Exception as e:
            import traceback
            error_msg = f"{str(e)}\n{traceback.format_exc()}"
            task.mark_failed(error_msg)
            print(f"[TaskManager] 任务出错: {task_id}, 错误: {e}")
            return None


task_manager = TaskManager()
