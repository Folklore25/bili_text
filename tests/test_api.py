import asyncio
from unittest.mock import patch, AsyncMock

from fastapi.testclient import TestClient

from app.main import app
from app.services.task_store import task_store

client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_analyze_video():
    with patch("app.api.v1.endpoints.video.process_video_task", new_callable=AsyncMock):
        response = client.post(
            "/api/v1/video/analyze",
            json={"url": "https://www.bilibili.com/video/BV1xx411c7XZ"},
        )
    assert response.status_code == 200
    data = response.json()
    assert "task_id" in data
    assert data["status"] == "pending"


def test_get_task_status_not_found():
    response = client.get("/api/v1/video/nonexistent-id/status")
    assert response.status_code == 404


def test_get_task_status_found():
    async def setup():
        task = await task_store.create()
        await task_store.update(task.task_id, status="processing", progress=50)
        return task.task_id

    task_id = asyncio.run(setup())
    response = client.get(f"/api/v1/video/{task_id}/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "processing"
    assert data["progress"] == 50


def test_get_task_result_not_found():
    response = client.get("/api/v1/video/nonexistent-id/result?format=json")
    assert response.status_code == 404


def test_get_task_result_not_completed():
    async def setup():
        task = await task_store.create()
        await task_store.update(task.task_id, status="processing")
        return task.task_id

    task_id = asyncio.run(setup())
    response = client.get(f"/api/v1/video/{task_id}/result?format=json")
    assert response.status_code == 400


def test_get_task_result_json():
    result_data = {
        "video_info": {"title": "测试", "duration": 60},
        "audio_transcript": [{"start": 0, "end": 5, "text": "你好"}],
        "visual_content": [{"timestamp": 2.0, "texts": ["标题"]}],
    }

    async def setup():
        task = await task_store.create()
        await task_store.update(task.task_id, status="completed", result=result_data)
        return task.task_id

    task_id = asyncio.run(setup())
    response = client.get(f"/api/v1/video/{task_id}/result?format=json")
    assert response.status_code == 200
    data = response.json()
    assert data["video_info"]["title"] == "测试"


def test_get_task_result_text():
    result_data = {
        "video_info": {"title": "测试", "duration": 60},
        "audio_transcript": [{"start": 0, "end": 5, "text": "你好"}],
        "visual_content": [],
    }

    async def setup():
        task = await task_store.create()
        await task_store.update(task.task_id, status="completed", result=result_data)
        return task.task_id

    task_id = asyncio.run(setup())
    response = client.get(f"/api/v1/video/{task_id}/result?format=text")
    assert response.status_code == 200
    assert "text/plain" in response.headers["content-type"]
    assert "标题：测试" in response.text


def test_analyze_video_invalid_url():
    response = client.post(
        "/api/v1/video/analyze",
        json={"url": "https://www.youtube.com/watch?v=abc123"},
    )
    assert response.status_code == 422


def test_analyze_video_b23_url():
    with patch("app.api.v1.endpoints.video.process_video_task", new_callable=AsyncMock):
        response = client.post(
            "/api/v1/video/analyze",
            json={"url": "https://b23.tv/abc123"},
        )
    assert response.status_code == 200
    data = response.json()
    assert "task_id" in data


def test_cors_preflight():
    response = client.options(
        "/api/v1/video/analyze",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 200
    assert "access-control-allow-origin" in response.headers
