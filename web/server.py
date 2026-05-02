"""
VideoSubtitleAI Web 版主服务器
基于 FastAPI 的全栈 Web 应用
"""
import asyncio
import logging
import shutil
import uuid
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, WebSocket, WebSocketDisconnect, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from .config import settings
from .tasks import task_manager, ProcessingTask, TaskStatus, ProcessingStage
from .processor import processor
from .websocket_manager import ws_manager, WSMessage, task_progress_monitor

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="VideoSubtitleAI - Web版音视频转字幕工具",
    description="基于 OpenAI Whisper 的本地离线音视频转字幕 Web 应用",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

web_dir = Path(__file__).parent
static_dir = web_dir / "static"
templates_dir = web_dir / "templates"

static_dir.mkdir(parents=True, exist_ok=True)
templates_dir.mkdir(parents=True, exist_ok=True)

app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
templates = Jinja2Templates(directory=str(templates_dir))


class ProcessOptions(BaseModel):
    model: str = settings.DEFAULT_MODEL
    language: str = settings.DEFAULT_LANGUAGE
    formats: List[str] = ["srt"]
    bilingual: bool = False
    embed_video: bool = False
    style: str = "default"
    font_name: Optional[str] = None
    font_size: Optional[int] = None
    font_color: Optional[str] = None
    outline_color: Optional[str] = None
    outline_width: Optional[int] = None
    position: str = "bottom"
    margin_v: Optional[int] = None
    embed_quality: str = "high"
    embed_gpu: bool = False


class EditOperation(BaseModel):
    operation: str
    segment_id: int
    new_text: Optional[str] = None
    new_start: Optional[float] = None
    new_end: Optional[float] = None
    split_time: Optional[float] = None
    merge_with_next: Optional[bool] = None


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "settings": settings,
            "models": settings.AVAILABLE_MODELS,
            "languages": settings.AVAILABLE_LANGUAGES,
            "formats": settings.AVAILABLE_EXPORT_FORMATS,
        }
    )


@app.get("/editor", response_class=HTMLResponse)
async def editor(request: Request, task_id: str = None):
    return templates.TemplateResponse(
        "editor.html",
        {
            "request": request,
            "task_id": task_id,
        }
    )


@app.get("/batch", response_class=HTMLResponse)
async def batch_page(request: Request):
    return templates.TemplateResponse(
        "batch.html",
        {
            "request": request,
            "settings": settings,
            "models": settings.AVAILABLE_MODELS,
            "languages": settings.AVAILABLE_LANGUAGES,
        }
    )


@app.get("/api/config")
async def get_config():
    return {
        "models": settings.AVAILABLE_MODELS,
        "languages": settings.AVAILABLE_LANGUAGES,
        "formats": settings.AVAILABLE_EXPORT_FORMATS,
        "max_file_size": settings.MAX_FILE_SIZE,
        "supported_audio_formats": settings.SUPPORTED_AUDIO_FORMATS,
        "supported_video_formats": settings.SUPPORTED_VIDEO_FORMATS,
    }


@app.post("/api/upload")
async def upload_file(
    file: UploadFile = File(...),
):
    file_ext = Path(file.filename).suffix.lower()
    
    if not settings.is_supported_format(file_ext):
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式: {file_ext}。支持的格式: {', '.join(settings.SUPPORTED_AUDIO_FORMATS + settings.SUPPORTED_VIDEO_FORMATS)}"
        )
    
    upload_id = str(uuid.uuid4())
    saved_filename = f"{upload_id}_{file.filename}"
    saved_path = settings.UPLOAD_DIR / saved_filename
    
    file_size = 0
    with open(saved_path, "wb") as buffer:
        while chunk := await file.read(8192):
            file_size += len(chunk)
            buffer.write(chunk)
            
            if file_size > settings.MAX_FILE_SIZE:
                saved_path.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=400,
                    detail=f"文件过大。最大允许: {settings.MAX_FILE_SIZE / (1024*1024):.0f} MB"
                )
    
    task = task_manager.create_task(
        input_files=[str(saved_path)],
        metadata={
            'original_filename': file.filename,
            'file_size': file_size,
            'file_extension': file_ext,
            'is_batch': False,
        }
    )
    
    return {
        "success": True,
        "task_id": task.task_id,
        "filename": file.filename,
        "file_size": file_size,
        "is_video": settings.is_video_format(file_ext),
    }


@app.post("/api/upload/batch")
async def upload_batch(
    files: List[UploadFile] = File(...),
):
    saved_files = []
    errors = []
    
    for file in files:
        file_ext = Path(file.filename).suffix.lower()
        
        if not settings.is_supported_format(file_ext):
            errors.append({
                "filename": file.filename,
                "error": f"不支持的格式: {file_ext}"
            })
            continue
        
        upload_id = str(uuid.uuid4())
        saved_filename = f"{upload_id}_{file.filename}"
        saved_path = settings.UPLOAD_DIR / saved_filename
        
        try:
            file_size = 0
            with open(saved_path, "wb") as buffer:
                while chunk := await file.read(8192):
                    file_size += len(chunk)
                    buffer.write(chunk)
                    
                    if file_size > settings.MAX_FILE_SIZE:
                        saved_path.unlink(missing_ok=True)
                        errors.append({
                            "filename": file.filename,
                            "error": f"文件过大 (>{settings.MAX_FILE_SIZE / (1024*1024):.0f}MB)"
                        })
                        continue
            
            saved_files.append({
                "path": str(saved_path),
                "filename": file.filename,
                "file_size": file_size,
                "is_video": settings.is_video_format(file_ext),
            })
        except Exception as e:
            errors.append({
                "filename": file.filename,
                "error": str(e)
            })
    
    if not saved_files:
        raise HTTPException(
            status_code=400,
            detail=f"没有成功上传的文件。错误: {errors}"
        )
    
    task = task_manager.create_task(
        input_files=[f["path"] for f in saved_files],
        metadata={
            'files_info': saved_files,
            'is_batch': True,
            'total_files': len(saved_files),
        }
    )
    
    return {
        "success": True,
        "task_id": task.task_id,
        "total_files": len(saved_files),
        "files": saved_files,
        "errors": errors,
    }


@app.post("/api/process/{task_id}")
async def start_processing(
    task_id: str,
    options: ProcessOptions,
):
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"任务不存在: {task_id}")
    
    if task.is_running:
        raise HTTPException(status_code=400, detail="任务正在运行中")
    
    task.options = options.dict()
    
    async def process_wrapper(t: ProcessingTask):
        monitor_task = asyncio.create_task(task_progress_monitor(t))
        
        try:
            if len(t.input_files) > 1:
                result = await processor.process_batch(t)
            else:
                result = await processor.process_single_file(t)
            return result
        finally:
            monitor_task.cancel()
            try:
                await monitor_task
            except asyncio.CancelledError:
                pass
    
    asyncio.create_task(
        task_manager.start_task(task_id, process_wrapper)
    )
    
    return {
        "success": True,
        "task_id": task_id,
        "message": "处理已开始",
    }


@app.get("/api/tasks")
async def list_tasks(status: str = None):
    if status == "running":
        tasks = task_manager.get_running_tasks()
    elif status == "finished":
        tasks = task_manager.get_finished_tasks()
    else:
        tasks = task_manager.get_all_tasks()
    
    return {
        "tasks": [t.to_dict() for t in tasks],
        "total": len(tasks),
    }


@app.get("/api/tasks/{task_id}")
async def get_task(task_id: str):
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"任务不存在: {task_id}")
    
    return task.to_dict()


@app.post("/api/tasks/{task_id}/cancel")
async def cancel_task(task_id: str):
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"任务不存在: {task_id}")
    
    if not task.is_running:
        raise HTTPException(status_code=400, detail="任务未在运行")
    
    success = task_manager.cancel_task(task_id)
    
    return {
        "success": success,
        "message": "取消请求已发送" if success else "取消失败",
    }


@app.delete("/api/tasks/{task_id}")
async def delete_task(task_id: str):
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"任务不存在: {task_id}")
    
    if task.is_running:
        raise HTTPException(status_code=400, detail="无法删除正在运行的任务")
    
    for file_path in task.input_files:
        try:
            Path(file_path).unlink(missing_ok=True)
        except Exception as e:
            logger.warning(f"Failed to delete input file: {file_path}, error: {e}")
    
    success = task_manager.remove_task(task_id)
    
    return {
        "success": success,
    }


@app.get("/api/download/{task_id}/{format_type}")
async def download_file(task_id: str, format_type: str):
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"任务不存在: {task_id}")
    
    if not task.is_finished:
        raise HTTPException(status_code=400, detail="任务尚未完成")
    
    file_path = task.output_files.get(format_type)
    if not file_path:
        available_formats = list(task.output_files.keys())
        raise HTTPException(
            status_code=404, 
            detail=f"格式 {format_type} 不存在。可用格式: {available_formats}"
        )
    
    path = Path(file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="文件不存在")
    
    return FileResponse(
        path=path,
        filename=path.name,
        media_type="application/octet-stream",
    )


@app.post("/api/editor/{task_id}/save")
async def save_edited_subtitles(
    task_id: str,
    segments: List[Dict[str, Any]],
):
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"任务不存在: {task_id}")
    
    from subtitle_models import SubtitleDocument, SubtitleSegment
    from subtitle_exporter import SubtitleExporter, create_styled_ass_style
    
    doc_segments = []
    for seg_data in segments:
        seg = SubtitleSegment(
            id=seg_data.get('id', 0),
            start=seg_data.get('start', 0.0),
            end=seg_data.get('end', 0.0),
            text=seg_data.get('text', ''),
            text_zh=seg_data.get('text_zh', ''),
            text_en=seg_data.get('text_en', ''),
            is_bilingual=seg_data.get('is_bilingual', False),
        )
        doc_segments.append(seg)
    
    doc = SubtitleDocument(segments=doc_segments)
    
    input_path = Path(task.input_files[0]) if task.input_files else Path("unknown")
    output_base = settings.OUTPUT_DIR / input_path.stem
    output_base.mkdir(parents=True, exist_ok=True)
    
    base_output = str(output_base / f"{input_path.stem}_edited")
    
    exporter = SubtitleExporter()
    output_files = {}
    
    srt_path = exporter.export_to_srt(doc, f"{base_output}.srt")
    output_files['srt'] = srt_path
    
    ass_path = exporter.export_to_ass(doc, f"{base_output}.ass", create_styled_ass_style())
    output_files['ass'] = ass_path
    
    vtt_path = exporter.export_to_vtt(doc, f"{base_output}.vtt")
    output_files['vtt'] = vtt_path
    
    task.output_files.update(output_files)
    
    if task.result is None:
        task.result = {}
    task.result['edited_subtitles'] = True
    
    return {
        "success": True,
        "output_files": output_files,
    }


@app.websocket("/ws/{task_id}")
async def websocket_endpoint(websocket: WebSocket, task_id: str):
    await ws_manager.connect(websocket, task_id)
    
    try:
        task = task_manager.get_task(task_id)
        if task:
            await ws_manager.send_task_progress(task)
        
        while True:
            data = await websocket.receive_text()
            try:
                message = WSMessage.from_json(data)
                
                if message.type == "ping":
                    await ws_manager._send_to_websocket(
                        websocket, 
                        WSMessage(type="pong", task_id=task_id)
                    )
                    
            except json.JSONDecodeError:
                logger.warning(f"Invalid WebSocket message: {data}")
                
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket, task_id)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await ws_manager.disconnect(websocket, task_id)


@app.websocket("/ws")
async def websocket_broadcast(websocket: WebSocket):
    await ws_manager.connect(websocket, 'broadcast')
    
    try:
        all_tasks = task_manager.get_all_tasks()
        await ws_manager.broadcast_task_list(all_tasks)
        
        while True:
            data = await websocket.receive_text()
            
    except WebSocketDisconnect:
        await ws_manager.disconnect(websocket, 'broadcast')


@app.on_event("startup")
async def startup_event():
    logger.info("=" * 60)
    logger.info("  VideoSubtitleAI Web 版启动中...")
    logger.info("=" * 60)
    logger.info(f"  上传目录: {settings.UPLOAD_DIR}")
    logger.info(f"  输出目录: {settings.OUTPUT_DIR}")
    logger.info(f"  临时目录: {settings.TEMP_DIR}")
    logger.info(f"  支持格式: {settings.SUPPORTED_AUDIO_FORMATS + settings.SUPPORTED_VIDEO_FORMATS}")
    logger.info(f"  最大文件大小: {settings.MAX_FILE_SIZE / (1024*1024):.0f} MB")
    logger.info(f"  最大并发任务: {settings.MAX_CONCURRENT_TASKS}")
    logger.info("=" * 60)
    logger.info("  访问地址: http://localhost:8000")
    logger.info("=" * 60)


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("VideoSubtitleAI Web 版正在关闭...")
