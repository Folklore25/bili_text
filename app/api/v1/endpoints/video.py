import asyncio

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from typing import Literal

from app.api.v1.models.request import AnalyzeRequest
from app.api.v1.models.response import TaskResponse, StatusResponse
from app.services.formatter import Formatter
from app.services.pipeline import process_video_task
from app.services.task_store import task_store

router = APIRouter(prefix="/video", tags=["video"])


@router.post("/analyze", response_model=TaskResponse)
async def analyze_video(request: AnalyzeRequest, req: Request):
    task = await task_store.create()
    options = request.options.model_dump()
    bg_task = asyncio.create_task(process_video_task(task.task_id, request.url, options))

    # 注册到 app.state 以支持优雅关闭
    background_tasks: set = req.app.state.background_tasks
    background_tasks.add(bg_task)
    bg_task.add_done_callback(background_tasks.discard)

    return TaskResponse(
        task_id=task.task_id,
        status="pending",
        message="任务已创建",
    )


@router.get("/{task_id}/status", response_model=StatusResponse)
async def get_task_status(task_id: str):
    task = await task_store.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return StatusResponse(
        task_id=task.task_id,
        status=task.status,
        progress=task.progress,
        message=task.message,
    )


@router.get("/{task_id}/result")
async def get_task_result(
    task_id: str,
    format: Literal["json", "text"] = Query(default="json"),
):
    task = await task_store.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    if task.status != "completed":
        raise HTTPException(status_code=400, detail="任务尚未完成")

    if format == "text":
        formatter = Formatter()
        text = formatter.to_text(
            task.result["video_info"],
            task.result["audio_transcript"],
            task.result["visual_content"],
            task.result.get("scene_descriptions"),
        )
        return PlainTextResponse(text)

    return task.result
