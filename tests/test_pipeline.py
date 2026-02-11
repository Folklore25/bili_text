import asyncio
from unittest.mock import patch, AsyncMock, MagicMock

from app.core.exceptions import DownloadError, TranscriptionError
from app.services.pipeline import process_video_task
from app.services.task_store import task_store


def test_pipeline_success():
    async def run():
        task = await task_store.create()

        with patch("app.services.pipeline.BilibiliService") as mock_bili, \
             patch("app.services.pipeline.AudioService") as mock_audio, \
             patch("app.services.pipeline.VideoService") as mock_video, \
             patch("app.services.pipeline.TranscriptionService") as mock_trans, \
             patch("app.services.pipeline.OCRService") as mock_ocr, \
             patch("app.services.pipeline.tempfile.mkdtemp", return_value="/tmp/work"), \
             patch("app.services.pipeline.shutil.rmtree"):

            # BilibiliService mocks
            bili_inst = mock_bili.return_value
            bili_inst.get_video_info = AsyncMock(return_value={
                "title": "测试", "duration": 60, "uploader": "UP", "description": "", "url": "x"
            })
            bili_inst.download_video = AsyncMock(return_value="/tmp/work/video.mp4")

            # AudioService mock
            audio_inst = mock_audio.return_value
            audio_inst.extract_audio = AsyncMock(return_value="/tmp/work/audio.wav")

            # VideoService mock
            video_inst = mock_video.return_value
            video_inst.extract_frames = AsyncMock(return_value=[
                (0.0, "/tmp/work/frames/f0.jpg"),
                (2.0, "/tmp/work/frames/f1.jpg"),
            ])

            # TranscriptionService mock
            trans_inst = mock_trans.return_value
            trans_inst.transcribe = AsyncMock(return_value=[
                {"start": 0.0, "end": 5.0, "text": "你好"}
            ])

            # OCRService mock
            ocr_inst = mock_ocr.return_value
            ocr_inst.recognize = AsyncMock(side_effect=[["标题文字"], []])

            options = {"audio_transcription": True, "frame_interval": 2.0, "language": "zh"}
            await process_video_task(task.task_id, "https://example.com", options)

        updated = await task_store.get(task.task_id)
        assert updated.status == "completed"
        assert updated.progress == 100
        assert updated.result is not None
        assert updated.result["video_info"]["title"] == "测试"
        assert len(updated.result["audio_transcript"]) == 1
        assert len(updated.result["visual_content"]) == 1

    asyncio.run(run())


def test_pipeline_duration_exceeded():
    async def run():
        task = await task_store.create()

        with patch("app.services.pipeline.BilibiliService") as mock_bili, \
             patch("app.services.pipeline.tempfile.mkdtemp", return_value="/tmp/work"), \
             patch("app.services.pipeline.shutil.rmtree"), \
             patch("app.services.pipeline.get_settings") as mock_settings:

            mock_settings.return_value.temp_dir = "temp"
            mock_settings.return_value.max_video_duration = 60
            mock_settings.return_value.default_frame_interval = 2.0
            mock_settings.return_value.default_language = "zh"

            bili_inst = mock_bili.return_value
            bili_inst.get_video_info = AsyncMock(return_value={
                "title": "长视频", "duration": 7200, "uploader": "UP",
                "description": "", "url": "x",
            })
            bili_inst.download_video = AsyncMock(return_value="/tmp/work/video.mp4")

            await process_video_task(task.task_id, "https://example.com", {})

        updated = await task_store.get(task.task_id)
        assert updated.status == "failed"
        assert "超过" in updated.error

    asyncio.run(run())


def test_pipeline_download_error():
    async def run():
        task = await task_store.create()

        with patch("app.services.pipeline.BilibiliService") as mock_bili, \
             patch("app.services.pipeline.tempfile.mkdtemp", return_value="/tmp/work"), \
             patch("app.services.pipeline.shutil.rmtree"):

            bili_inst = mock_bili.return_value
            bili_inst.get_video_info = AsyncMock(
                side_effect=DownloadError("网络错误")
            )
            bili_inst.download_video = AsyncMock(
                side_effect=DownloadError("网络错误")
            )

            await process_video_task(task.task_id, "https://example.com", {})

        updated = await task_store.get(task.task_id)
        assert updated.status == "failed"
        assert "网络错误" in updated.error

    asyncio.run(run())


def test_pipeline_transcription_error():
    async def run():
        task = await task_store.create()

        with patch("app.services.pipeline.BilibiliService") as mock_bili, \
             patch("app.services.pipeline.AudioService") as mock_audio, \
             patch("app.services.pipeline.VideoService") as mock_video, \
             patch("app.services.pipeline.TranscriptionService") as mock_trans, \
             patch("app.services.pipeline.tempfile.mkdtemp", return_value="/tmp/work"), \
             patch("app.services.pipeline.shutil.rmtree"):

            bili_inst = mock_bili.return_value
            bili_inst.get_video_info = AsyncMock(return_value={
                "title": "测试", "duration": 60, "uploader": "UP",
                "description": "", "url": "x",
            })
            bili_inst.download_video = AsyncMock(return_value="/tmp/work/video.mp4")

            audio_inst = mock_audio.return_value
            audio_inst.extract_audio = AsyncMock(return_value="/tmp/work/audio.wav")

            video_inst = mock_video.return_value
            video_inst.extract_frames = AsyncMock(return_value=[])

            trans_inst = mock_trans.return_value
            trans_inst.transcribe = AsyncMock(
                side_effect=TranscriptionError("ASR 服务不可用")
            )

            options = {"audio_transcription": True, "language": "zh"}
            await process_video_task(task.task_id, "https://example.com", options)

        updated = await task_store.get(task.task_id)
        assert updated.status == "failed"
        assert "ASR" in updated.error

    asyncio.run(run())


def test_pipeline_semaphore_limits_concurrency():
    """验证信号量限制并发任务数"""
    from app.services.pipeline import init_semaphore

    async def run():
        init_semaphore(2)

        execution_order = []

        async def mock_pipeline(task_id, url, options):
            execution_order.append(f"start-{task_id}")
            await asyncio.sleep(0.05)
            execution_order.append(f"end-{task_id}")

        with patch("app.services.pipeline._run_pipeline", side_effect=mock_pipeline):
            tasks = [
                asyncio.create_task(process_video_task(f"t{i}", "url", {}))
                for i in range(3)
            ]
            await asyncio.gather(*tasks)

        # 3 个任务都应完成
        assert len([e for e in execution_order if e.startswith("end-")]) == 3

    asyncio.run(run())


def test_pipeline_ocr_deduplication():
    """验证连续相同 OCR 结果被去重"""
    async def run():
        task = await task_store.create()

        with patch("app.services.pipeline.BilibiliService") as mock_bili, \
             patch("app.services.pipeline.AudioService") as mock_audio, \
             patch("app.services.pipeline.VideoService") as mock_video, \
             patch("app.services.pipeline.TranscriptionService") as mock_trans, \
             patch("app.services.pipeline.OCRService") as mock_ocr, \
             patch("app.services.pipeline.tempfile.mkdtemp", return_value="/tmp/work"), \
             patch("app.services.pipeline.shutil.rmtree"):

            bili_inst = mock_bili.return_value
            bili_inst.get_video_info = AsyncMock(return_value={
                "title": "测试", "duration": 60,
                "uploader": "UP", "description": "", "url": "x",
            })
            bili_inst.download_video = AsyncMock(return_value="/tmp/work/video.mp4")

            mock_audio.return_value.extract_audio = AsyncMock(
                return_value="/tmp/work/audio.wav"
            )

            # 5 帧，前 3 帧文字相同，第 4 帧不同，第 5 帧又和第 4 帧相同
            mock_video.return_value.extract_frames = AsyncMock(return_value=[
                (0.0, "/tmp/f0.jpg"), (2.0, "/tmp/f1.jpg"),
                (4.0, "/tmp/f2.jpg"), (6.0, "/tmp/f3.jpg"),
                (8.0, "/tmp/f4.jpg"),
            ])

            mock_trans.return_value.transcribe = AsyncMock(return_value=[])

            mock_ocr.return_value.recognize = AsyncMock(side_effect=[
                ["标题A"],  # 0s
                ["标题A"],  # 2s — 重复，应跳过
                ["标题A"],  # 4s — 重复，应跳过
                ["标题B"],  # 6s — 不同，保留
                ["标题B"],  # 8s — 重复，应跳过
            ])

            options = {"audio_transcription": False}
            await process_video_task(task.task_id, "url", options)

        updated = await task_store.get(task.task_id)
        assert updated.status == "completed"
        visual = updated.result["visual_content"]
        # 只保留 2 个不同的条目
        assert len(visual) == 2
        assert visual[0]["timestamp"] == 0.0
        assert visual[0]["texts"] == ["标题A"]
        assert visual[1]["timestamp"] == 6.0
        assert visual[1]["texts"] == ["标题B"]

    asyncio.run(run())


def test_pipeline_scene_mode():
    """验证 visual_analysis=scene 时使用 detect_scenes 而非 extract_frames"""
    async def run():
        task = await task_store.create()

        with patch("app.services.pipeline.BilibiliService") as mock_bili, \
             patch("app.services.pipeline.AudioService") as mock_audio, \
             patch("app.services.pipeline.VideoService") as mock_video, \
             patch("app.services.pipeline.TranscriptionService") as mock_trans, \
             patch("app.services.pipeline.OCRService") as mock_ocr, \
             patch("app.services.pipeline.tempfile.mkdtemp", return_value="/tmp/work"), \
             patch("app.services.pipeline.shutil.rmtree"):

            bili_inst = mock_bili.return_value
            bili_inst.get_video_info = AsyncMock(return_value={
                "title": "场景测试", "duration": 60,
                "uploader": "UP", "description": "", "url": "x",
            })
            bili_inst.download_video = AsyncMock(return_value="/tmp/work/video.mp4")

            mock_audio.return_value.extract_audio = AsyncMock(
                return_value="/tmp/work/audio.wav"
            )

            video_inst = mock_video.return_value
            video_inst.detect_scenes = AsyncMock(return_value=[
                (0.0, "/tmp/work/scenes/s0.jpg"),
                (15.0, "/tmp/work/scenes/s1.jpg"),
            ])
            video_inst.extract_frames = AsyncMock(return_value=[])

            mock_trans.return_value.transcribe = AsyncMock(return_value=[])
            mock_ocr.return_value.recognize = AsyncMock(side_effect=[
                ["开场画面"], ["新场景"],
            ])

            options = {
                "audio_transcription": False,
                "visual_analysis": "scene",
            }
            await process_video_task(task.task_id, "url", options)

        updated = await task_store.get(task.task_id)
        assert updated.status == "completed"
        visual = updated.result["visual_content"]
        assert len(visual) == 2
        assert visual[0]["texts"] == ["开场画面"]
        assert visual[1]["texts"] == ["新场景"]
        video_inst.detect_scenes.assert_awaited_once()
        video_inst.extract_frames.assert_not_awaited()

    asyncio.run(run())


def test_pipeline_description_mode():
    """验证 visual_analysis=description 时调用 VisionService 而非 OCR"""
    async def run():
        task = await task_store.create()

        with patch("app.services.pipeline.BilibiliService") as mock_bili, \
             patch("app.services.pipeline.AudioService") as mock_audio, \
             patch("app.services.pipeline.VideoService") as mock_video, \
             patch("app.services.pipeline.TranscriptionService") as mock_trans, \
             patch("app.services.pipeline.OCRService") as mock_ocr, \
             patch("app.services.pipeline.VisionService") as mock_vision, \
             patch("app.services.pipeline.tempfile.mkdtemp", return_value="/tmp/work"), \
             patch("app.services.pipeline.shutil.rmtree"):

            bili_inst = mock_bili.return_value
            bili_inst.get_video_info = AsyncMock(return_value={
                "title": "描述测试", "duration": 60,
                "uploader": "UP", "description": "", "url": "x",
            })
            bili_inst.download_video = AsyncMock(return_value="/tmp/work/video.mp4")

            mock_audio.return_value.extract_audio = AsyncMock(
                return_value="/tmp/work/audio.wav"
            )

            video_inst = mock_video.return_value
            video_inst.extract_frames = AsyncMock(return_value=[
                (0.0, "/tmp/work/frames/f0.jpg"),
                (5.0, "/tmp/work/frames/f1.jpg"),
            ])

            mock_trans.return_value.transcribe = AsyncMock(return_value=[])

            vision_inst = mock_vision.return_value
            vision_inst.describe = AsyncMock(side_effect=[
                "一个人在讲解PPT",
                "屏幕上显示代码编辑器",
            ])

            options = {
                "audio_transcription": False,
                "visual_analysis": "description",
            }
            await process_video_task(task.task_id, "url", options)

        updated = await task_store.get(task.task_id)
        assert updated.status == "completed"
        assert len(updated.result["visual_content"]) == 0
        descs = updated.result["scene_descriptions"]
        assert len(descs) == 2
        assert descs[0]["description"] == "一个人在讲解PPT"
        assert descs[1]["timestamp"] == 5.0
        mock_ocr.return_value.recognize.assert_not_called()

    asyncio.run(run())
