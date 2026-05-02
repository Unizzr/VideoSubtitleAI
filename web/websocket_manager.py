"""
VideoSubtitleAI Web 版 WebSocket 连接管理模块
"""
import sys
import json
import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass, asdict
from fastapi import WebSocket

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

logger = logging.getLogger(__name__)


@dataclass
class WSMessage:
    type: str
    task_id: str
    data: Any = None
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow().isoformat() + "Z"
    
    def to_json(self) -> str:
        return json.dumps({
            "type": self.type,
            "task_id": self.task_id,
            "data": self.data,
            "timestamp": self.timestamp,
        }, ensure_ascii=False)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'WSMessage':
        data = json.loads(json_str)
        return cls(
            type=data.get("type"),
            task_id=data.get("task_id"),
            data=data.get("data"),
            timestamp=data.get("timestamp"),
        )


class WebSocketManager:
    def __init__(self):
        self._connections: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, task_id: str):
        await websocket.accept()
        if task_id not in self._connections:
            self._connections[task_id] = []
        self._connections[task_id].append(websocket)
        print(f"[WebSocketManager] 已连接: {task_id}, 当前连接数: {len(self._connections[task_id])}")
    
    async def disconnect(self, websocket: WebSocket, task_id: str):
        if task_id in self._connections:
            if websocket in self._connections[task_id]:
                self._connections[task_id].remove(websocket)
                print(f"[WebSocketManager] 已断开: {task_id}, 剩余连接数: {len(self._connections[task_id])}")
            if not self._connections[task_id]:
                del self._connections[task_id]
    
    async def send_to_task(self, message: WSMessage, task_id: str):
        if task_id in self._connections:
            disconnected = []
            for ws in self._connections[task_id]:
                try:
                    await ws.send_text(message.to_json())
                except Exception as e:
                    print(f"[WebSocketManager] 发送消息失败: {e}")
                    disconnected.append(ws)
            
            for ws in disconnected:
                await self.disconnect(ws, task_id)
    
    async def send_task_progress(self, task):
        if not task:
            return
        
        from .tasks import ProcessingTask
        
        message = WSMessage(
            type='task_progress',
            task_id=task.task_id,
            data=task.to_dict() if hasattr(task, 'to_dict') else str(task),
        )
        await self.send_to_task(message, task.task_id)
    
    async def send_task_status_change(self, task):
        message = WSMessage(
            type='task_status',
            task_id=task.task_id,
            data={
                'status': task.status.value if hasattr(task.status, 'value') else str(task.status),
                'error': task.error,
            },
        )
        await self.send_to_task(message, task.task_id)
    
    async def send_log_message(self, task_id: str, message: str, level: str = "INFO"):
        ws_msg = WSMessage(
            type='task_log',
            task_id=task_id,
            data={
                'message': message,
                'level': level,
                'timestamp': datetime.now().isoformat(),
            },
        )
        await self.send_to_task(ws_msg, task_id)
    
    async def broadcast_task_list(self, tasks):
        from .tasks import ProcessingTask
        
        message = WSMessage(
            type='task_list',
            task_id='broadcast',
            data={
                'tasks': [t.to_dict() for t in tasks],
            },
        )
        await self.send_to_task(message, 'broadcast')
    
    async def _send_to_websocket(self, websocket: WebSocket, message: WSMessage):
        try:
            await websocket.send_text(message.to_json())
        except Exception as e:
            print(f"[WebSocketManager] 直接发送失败: {e}")


ws_manager = WebSocketManager()


async def task_progress_monitor(task, interval: float = 0.3):
    from .tasks import ProcessingTask
    
    while not task.is_finished:
        if task.is_cancelled:
            break
        
        await ws_manager.send_task_progress(task)
        await asyncio.sleep(interval)
    
    await ws_manager.send_task_progress(task)
    await ws_manager.send_task_status_change(task)
