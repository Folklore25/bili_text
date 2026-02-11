import asyncio
import logging
import time
import uuid
from dataclasses import dataclass, field
from typing import Any


logger = logging.getLogger(__name__)


@dataclass
class Task:
    task_id: str
    status: str = "pending"
    progress: int = 0
    message: str = ""
    result: Any = None
    error: str = ""
    created_at: float = field(default_factory=time.time)


class TaskStore:
    """内存任务存储"""

    def __init__(self):
        self._tasks: dict[str, Task] = {}
        self._lock = asyncio.Lock()

    async def create(self) -> Task:
        task = Task(task_id=str(uuid.uuid4()))
        async with self._lock:
            self._tasks[task.task_id] = task
        logger.info("任务创建: %s", task.task_id)
        await self.cleanup_expired()
        return task

    async def get(self, task_id: str) -> Task | None:
        async with self._lock:
            return self._tasks.get(task_id)

    async def update(self, task_id: str, **kwargs) -> Task | None:
        async with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                return None
            for key, value in kwargs.items():
                if hasattr(task, key):
                    setattr(task, key, value)
        if "status" in kwargs:
            logger.info("任务 %s 状态变更: %s", task_id, kwargs["status"])
        return task

    async def cleanup_expired(self, ttl: int | None = None) -> int:
        """清理已完成/失败且超过 TTL 的任务，返回清理数量"""
        if ttl is None:
            from app.core.config import get_settings
            ttl = get_settings().task_ttl_seconds

        now = time.time()
        expired_ids = []
        async with self._lock:
            for tid, task in self._tasks.items():
                if task.status in ("completed", "failed"):
                    if now - task.created_at > ttl:
                        expired_ids.append(tid)
            for tid in expired_ids:
                del self._tasks[tid]

        if expired_ids:
            logger.info("清理过期任务: %d 个", len(expired_ids))
        return len(expired_ids)


task_store = TaskStore()
