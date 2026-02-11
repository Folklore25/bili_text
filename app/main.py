import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.endpoints.video import router as video_router
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.services.pipeline import init_semaphore

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    setup_logging(debug=settings.debug)
    os.makedirs(settings.temp_dir, exist_ok=True)
    init_semaphore(settings.max_concurrent_tasks)

    yield

    # 优雅关闭：取消所有未完成的后台任务
    tasks = app.state.background_tasks.copy()
    if tasks:
        logger.info("正在取消 %d 个后台任务", len(tasks))
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


app = FastAPI(
    title="Bilibili 视频内容提取 API",
    version="0.1.0",
    lifespan=lifespan,
)

app.state.background_tasks = set()

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(video_router, prefix="/api/v1")


@app.get("/health")
async def health_check():
    return {"status": "ok"}


# 静态文件与前端页面
_static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.isdir(_static_dir):
    @app.get("/")
    async def index():
        return FileResponse(os.path.join(_static_dir, "index.html"))

    app.mount("/static", StaticFiles(directory=_static_dir), name="static")
