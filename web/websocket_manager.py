"""
WebSocket 连接管理模块
用于实时推送任务进度和日志
"""
import asyncio
import json
import logging
from typing import Dict, Set, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime
from fastapi import WebSocket

from .tasks import ProcessingTask, TaskStatus, ProcessingStage

logger = logging.getLogger(__name__)


@dataclass
class WSMessage:
    type: str
    task_id: str
    data: Optional[Dict[str, Any]] = None
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()
    
    def to_json(self) -> str:
        return json.dumps({
            'type': self.type,
            'task_id': self.task_id,
            'data': self.data,
            'timestamp': self.timestamp,
        }, ensure_ascii=False)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'WSMessage':
        data = json.loads(json_str)
        return cls(
            type=data.get('type', ''),
            task_id=data.get('task_id', ''),
            data=data.get('data'),
            timestamp=data.get('timestamp'),
        )


class WebSocketManager:
    _instance: Optional['WebSocketManager'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        self._lock = asyncio.Lock()
        self._initialized = True
        
        logger.info("WebSocketManager initialized")
    
    async def connect(self, websocket: WebSocket, task_id: str = None):
        await websocket.accept()
        
        async with self._lock:
            if task_id:
                if task_id not in self.active_connections:
                    self.active_connections[task_id] = set()
                self.active_connections[task_id].add(websocket)
            
            if 'broadcast' not in self.active_connections:
                self.active_connections['broadcast'] = set()
            self.active_connections['broadcast'].add(websocket)
        
        logger.info(f"WebSocket connected for task: {task_id or 'broadcast'}")
    
    async def disconnect(self, websocket: WebSocket, task_id: str = None):
        async with self._lock:
            if task_id and task_id in self.active_connections:
                self.active_connections[task_id].discard(websocket)
                if not self.active_connections[task_id]:
                    del self.active_connections[task_id]
            
            if 'broadcast' in self.active_connections:
                self.active_connections['broadcast'].discard(websocket)
                if not self.active_connections['broadcast']:
                    del self.active_connections['broadcast']
        
        logger.info(f"WebSocket disconnected for task: {task_id or 'broadcast'}")
    
    async def _send_to_websocket(self, websocket: WebSocket, message: WSMessage):
        try:
            await websocket.send_text(message.to_json())
        except Exception as e:
            logger.warning(f"Failed to send WebSocket message: {e}")
            async with self._lock:
                for connections in self.active_connections.values():
                    connections.discard(websocket)
    
    async def send_message(self, message: WSMessage, task_id: str = None):
        target_connections = set()
        
        async with self._lock:
            if task_id and task_id in self.active_connections:
                target_connections.update(self.active_connections[task_id])
            
            if 'broadcast' in self.active_connections:
                target_connections.update(self.active_connections['broadcast'])
        
        for websocket in target_connections:
            await self._send_to_websocket(websocket, message)
    
    async def send_task_progress(self, task: ProcessingTask):
        message = WSMessage(
            type='task_progress',
            task_id=task.task_id,
            data=task.to_dict(),
        )
        await self.send_message(message, task.task_id)
    
    async def send_task_status_change(self, task: ProcessingTask):
        message = WSMessage(
            type='task_status',
            task_id=task.task_id,
            data={
                'status': task.status.value if hasattr(task.status, 'value') else task.status,
                'duration': task.duration,
                'error': task.error,
            },
        )
        await self.send_message(message, task.task_id)
    
    async def send_log_message(self, task_id: str, log_message: str, level: str = 'info'):
        message = WSMessage(
            type='task_log',
            task_id=task_id,
            data={
                'message': log_message,
                'level': level,
                'timestamp': datetime.now().isoformat(),
            },
        )
        await self.send_message(message, task_id)
    
    async def broadcast_task_list(self, tasks: list):
        message = WSMessage(
            type='task_list',
            task_id='broadcast',
            data={
                'tasks': [t.to_dict() for t in tasks],
            },
        )
        await self.send_message(message, 'broadcast')
    
    async def send_file_upload_progress(
        self, 
        task_id: str, 
        filename: str, 
        progress: float, 
        total_size: int = 0,
        uploaded_size: int = 0
    ):
        message = WSMessage(
            type='upload_progress',
            task_id=task_id,
            data={
                'filename': filename,
                'progress': progress,
                'total_size': total_size,
                'uploaded_size': uploaded_size,
            },
        )
        await self.send_message(message, task_id)


# 全局 WebSocket 管理器实例
ws_manager = WebSocketManager()


async def task_progress_monitor(task: ProcessingTask, interval: float = 0.5):
    """
    任务进度监视器
    定期推送任务进度到 WebSocket
    """
    from .tasks import task_manager
    
    while not task.is_finished:
        await ws_manager.send_task_progress(task)
        await asyncio.sleep(interval)
    
    await ws_manager.send_task_progress(task)
    await ws_manager.send_task_status_change(task)
