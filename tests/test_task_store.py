import asyncio
import time
from unittest.mock import patch, MagicMock, AsyncMock

from app.services.task_store import task_store, Task, TaskStore


def test_task_store_create():
    async def run():
        task = await task_store.create()
        assert task.task_id
        assert task.status == "pending"
        assert task.progress == 0
    asyncio.run(run())


def test_task_store_get():
    async def run():
        task = await task_store.create()
        fetched = await task_store.get(task.task_id)
        assert fetched is not None
        assert fetched.task_id == task.task_id
    asyncio.run(run())


def test_task_store_get_missing():
    async def run():
        result = await task_store.get("nonexistent-id")
        assert result is None
    asyncio.run(run())


def test_task_store_update():
    async def run():
        task = await task_store.create()
        updated = await task_store.update(
            task.task_id, status="processing", progress=50
        )
        assert updated.status == "processing"
        assert updated.progress == 50
    asyncio.run(run())


def test_task_store_create_has_created_at():
    async def run():
        task = await task_store.create()
        assert task.created_at > 0
    asyncio.run(run())


def test_task_store_cleanup_expired():
    async def run():
        store = TaskStore()
        # 创建一个已完成的旧任务
        task = Task(task_id="old-1", status="completed", created_at=time.time() - 7200)
        async with store._lock:
            store._tasks["old-1"] = task

        # 创建一个仍在处理的旧任务（不应被清理）
        task2 = Task(task_id="old-2", status="processing", created_at=time.time() - 7200)
        async with store._lock:
            store._tasks["old-2"] = task2

        # 创建一个新的已完成任务（不应被清理）
        task3 = Task(task_id="new-1", status="completed", created_at=time.time())
        async with store._lock:
            store._tasks["new-1"] = task3

        cleaned = await store.cleanup_expired(ttl=3600)
        assert cleaned == 1
        assert await store.get("old-1") is None
        assert await store.get("old-2") is not None
        assert await store.get("new-1") is not None

    asyncio.run(run())
