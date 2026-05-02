"""
VideoSubtitleAI Web 版主服务器
基于 FastAPI 的全栈 Web 应用
"""
import asyncio
import json
import logging
import shutil
import uuid
import traceback
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, WebSocket, WebSocketDisconnect, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).parent.parent
import sys
sys.path.insert(0, str(PROJECT_ROOT))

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


class SaveSubtitlesRequest(BaseModel):
    segments: List[Dict[str, Any]]
    output_formats: List[str] = ["srt", "ass", "vtt"]
    style: Optional[Dict[str, Any]] = None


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
async def upload_file(file: UploadFile = File(...)):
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
    try:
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
    except Exception as e:
        saved_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"文件上传失败: {e}")
    
    task = task_manager.create_task(
        input_files=[str(saved_path)],
        metadata={
            'original_filename': file.filename,
            'file_size': file_size,
            'file_extension': file_ext,
            'is_batch': False,
        }
    )
    
    print(f"[Server] 文件已上传: {file.filename}, 任务ID: {task.task_id}")
    
    return {
        "success": True,
        "task_id": task.task_id,
        "filename": file.filename,
        "file_size": file_size,
        "is_video": settings.is_video_format(file_ext),
    }


@app.post("/api/upload/batch")
async def upload_batch(files: List[UploadFile] = File(...)):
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
            saved_path.unlink(missing_ok=True)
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
async def start_processing(task_id: str, options: ProcessOptions):
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"任务不存在: {task_id}")
    
    if task.is_running:
        raise HTTPException(status_code=400, detail="任务正在运行中")
    
    task.options = options.dict()
    print(f"[Server] 启动处理任务: {task_id}, 模型: {options.model}, 语言: {options.language}")
    
    async def process_wrapper(t: ProcessingTask):
        if len(t.input_files) > 1:
            result = await processor.process_batch(t)
        else:
            result = await processor.process_single_file(t)
        return result
    
    async def process_and_monitor(t: ProcessingTask):
        monitor_task = asyncio.create_task(task_progress_monitor(t, interval=0.3))
        
        try:
            return await task_manager.start_task(t.task_id, process_wrapper)
        finally:
            await ws_manager.send_task_progress(t)
            await ws_manager.send_task_status_change(t)
            
            monitor_task.cancel()
            try:
                await monitor_task
            except asyncio.CancelledError:
                pass
            except Exception as e:
                print(f"[Server] Monitor task error: {e}")
    
    asyncio.create_task(process_and_monitor(task))
    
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
    
    output_dir = settings.OUTPUT_DIR / task_id
    if output_dir.exists():
        try:
            shutil.rmtree(output_dir)
        except Exception as e:
            logger.warning(f"Failed to delete output directory: {output_dir}, error: {e}")
    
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


@app.get("/api/video/{task_id}/{filename}")
async def get_video_file(task_id: str, filename: str):
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"任务不存在: {task_id}")
    
    video_path = None
    
    if task.input_files and len(task.input_files) > 0:
        for input_file in task.input_files:
            input_path = Path(input_file)
            if input_path.name == filename:
                video_path = input_path
                break
    
    if video_path is None:
        upload_dir = settings.UPLOAD_DIR
        for file_path in upload_dir.glob("*"):
            if file_path.name == filename or file_path.name.endswith(filename):
                video_path = file_path
                break
    
    if video_path is None or not video_path.exists():
        raise HTTPException(status_code=404, detail="视频文件不存在")
    
    ext = video_path.suffix.lower()
    media_type = "video/mp4"
    if ext == ".webm":
        media_type = "video/webm"
    elif ext == ".ogg":
        media_type = "video/ogg"
    elif ext == ".mov":
        media_type = "video/quicktime"
    elif ext == ".avi":
        media_type = "video/x-msvideo"
    elif ext == ".mkv":
        media_type = "video/x-matroska"
    
    return FileResponse(
        path=str(video_path),
        media_type=media_type,
    )


@app.post("/api/editor/{task_id}/save")
async def save_edited_subtitles(task_id: str, request: SaveSubtitlesRequest):
    task = task_manager.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail=f"任务不存在: {task_id}")
    
    try:
        from subtitle_models import SubtitleDocument, SubtitleSegment, create_document_from_segments
        from subtitle_exporter import SubtitleExporter, create_styled_ass_style
        
        doc_segments = []
        for seg_data in request.segments:
            seg = SubtitleSegment(
                id=seg_data.get('id', 0),
                start=seg_data.get('start', 0.0),
                end=seg_data.get('end', 0.0),
                text=seg_data.get('text', ''),
                text_zh=seg_data.get('text_zh', ''),
                text_en=seg_data.get('text_en', ''),
                is_bilingual=seg_data.get('is_bilingual', False),
                bilingual_order=seg_data.get('bilingual_order', 'zh_en'),
            )
            doc_segments.append(seg)
        
        doc = SubtitleDocument(segments=doc_segments)
        
        input_path = Path(task.input_files[0]) if task.input_files else Path("unknown")
        
        output_dir = settings.OUTPUT_DIR / task_id
        output_dir.mkdir(parents=True, exist_ok=True)
        
        base_output = str(output_dir / f"{input_path.stem}_edited")
        
        exporter = SubtitleExporter()
        output_files = {}
        
        custom_style = None
        if request.style:
            font_name = request.style.get('font_name', 'Microsoft YaHei')
            font_size = int(request.style.get('font_size', 48))
            font_color = request.style.get('font_color', '#FFFFFF')
            outline_color = request.style.get('outline_color', '#000000')
            outline_width = int(request.style.get('outline_width', 2))
            position = request.style.get('position', 'bottom')
            margin_v = int(request.style.get('margin_v', 40))
            
            alignment_map = {'bottom': 2, 'middle': 5, 'top': 8}
            alignment = alignment_map.get(position, 2)
            
            from subtitle_models import SubtitleStyle
            custom_style = SubtitleStyle(
                name="Default",
                font_name=font_name,
                font_size=font_size,
                outline=outline_width,
                alignment=alignment,
                margin_v=margin_v,
            )
            custom_style.update_color_from_hex(font_color, "primary")
            custom_style.update_color_from_hex(outline_color, "outline")
            
            logger.info(f"[Editor] 使用自定义样式: font_size={font_size}, font_color={font_color}, outline_color={outline_color}")
        
        if 'srt' in request.output_formats:
            srt_path = exporter.export_to_srt(doc, f"{base_output}.srt")
            output_files['srt'] = srt_path
            logger.info(f"[Editor] 导出 SRT: {srt_path}")
        
        if 'ass' in request.output_formats:
            style = custom_style if custom_style else create_styled_ass_style()
            ass_path = exporter.export_to_ass(doc, f"{base_output}.ass", style)
            output_files['ass'] = ass_path
            logger.info(f"[Editor] 导出 ASS: {ass_path}")
        
        if 'vtt' in request.output_formats:
            vtt_path = exporter.export_to_vtt(doc, f"{base_output}.vtt")
            output_files['vtt'] = vtt_path
            logger.info(f"[Editor] 导出 VTT: {vtt_path}")
        
        task.output_files.update(output_files)
        
        if task.result is None:
            task.result = {}
        task.result['edited_subtitles'] = True
        
        return {
            "success": True,
            "output_files": output_files,
        }
        
    except Exception as e:
        error_msg = f"{str(e)}\n{traceback.format_exc()}"
        print(f"[Server] 保存编辑字幕失败: {error_msg}")
        raise HTTPException(status_code=500, detail=f"保存失败: {e}")


@app.websocket("/ws/{task_id}")
async def websocket_endpoint(websocket: WebSocket, task_id: str):
    await ws_manager.connect(websocket, task_id)
    
    try:
        task = task_manager.get_task(task_id)
        if task:
            await ws_manager.send_task_progress(task)
        
        while True:
            try:
                data = await websocket.receive_text()
                try:
                    msg_data = json.loads(data)
                    msg_type = msg_data.get("type")
                    
                    if msg_type == "ping":
                        await ws_manager._send_to_websocket(
                            websocket,
                            WSMessage(type="pong", task_id=task_id)
                        )
                    elif msg_type == "get_status" and task:
                        await ws_manager.send_task_progress(task)
                        
                except json.JSONDecodeError:
                    pass
                    
            except WebSocketDisconnect:
                break
                
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"[WebSocket] Error: {e}")
    finally:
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
        pass
    except Exception as e:
        print(f"[WebSocket Broadcast] Error: {e}")
    finally:
        await ws_manager.disconnect(websocket, 'broadcast')


@app.on_event("startup")
async def startup_event():
    print("=" * 70)
    print("  VideoSubtitleAI Web 版启动中...")
    print("=" * 70)
    print(f"  项目根目录: {PROJECT_ROOT}")
    print(f"  Web目录: {web_dir}")
    print(f"  上传目录: {settings.UPLOAD_DIR}")
    print(f"  输出目录: {settings.OUTPUT_DIR}")
    print(f"  支持格式: {settings.SUPPORTED_AUDIO_FORMATS + settings.SUPPORTED_VIDEO_FORMATS}")
    print(f"  最大文件: {settings.MAX_FILE_SIZE / (1024*1024):.0f} MB")
    print("=" * 70)
    print("  访问地址: http://localhost:8000")
    print("  API文档:  http://localhost:8000/docs")
    print("=" * 70)


@app.on_event("shutdown")
async def shutdown_event():
    print("VideoSubtitleAI Web 版正在关闭...")
