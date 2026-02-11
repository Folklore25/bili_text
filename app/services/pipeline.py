import asyncio
import logging
import os
import shutil
import tempfile

from app.core.config import get_settings
from app.core.exceptions import ServiceError
from app.services.audio import AudioService
from app.services.bilibili import BilibiliService
from app.services.formatter import Formatter
from app.services.ocr import OCRService
from app.services.task_store import task_store
from app.services.transcription import TranscriptionService
from app.services.video import VideoService
from app.services.vision import VisionService

logger = logging.getLogger(__name__)

_semaphore: asyncio.Semaphore | None = None


def init_semaphore(limit: int) -> None:
    """初始化并发控制信号量，在 lifespan startup 中调用"""
    global _semaphore
    _semaphore = asyncio.Semaphore(limit)
    logger.info("并发信号量初始化: 最大 %d 个任务", limit)


async def process_video_task(task_id: str, url: str, options: dict) -> None:
    """处理视频分析任务的完整流水线"""
    if _semaphore is not None:
        async with _semaphore:
            await _run_pipeline(task_id, url, options)
    else:
        await _run_pipeline(task_id, url, options)


async def _run_pipeline(task_id: str, url: str, options: dict) -> None:
    """流水线实际执行逻辑"""
    settings = get_settings()
    work_dir = tempfile.mkdtemp(dir=settings.temp_dir)

    try:
        # 10% — 下载视频 + 获取元信息
        logger.info("任务 %s 开始: %s", task_id, url)
        await task_store.update(
            task_id, status="processing", progress=10, message="正在下载视频"
        )
        bili = BilibiliService()
        video_info, video_path = await asyncio.gather(
            bili.get_video_info(url),
            bili.download_video(url, work_dir),
        )
        logger.info("任务 %s 下载完成", task_id)

        # 时长校验
        duration = video_info.get("duration", 0)
        if duration > settings.max_video_duration:
            logger.warning(
                "任务 %s 视频时长 %ds 超过限制 %ds",
                task_id, duration, settings.max_video_duration,
            )
            await task_store.update(
                task_id, status="failed", message="视频时长超过限制",
                error=f"视频时长 {duration}s 超过最大限制 {settings.max_video_duration}s",
            )
            return

        # 30% — 并行提取音频和截帧
        await task_store.update(task_id, progress=30, message="正在提取音频和画面")
        audio_path = os.path.join(work_dir, "audio.wav")
        frames_dir = os.path.join(work_dir, "frames")

        audio_svc = AudioService()
        video_svc = VideoService()
        interval = options.get("frame_interval", settings.default_frame_interval)
        visual_mode = options.get("visual_analysis", "ocr")

        # 根据模式选择帧提取策略
        extract_tasks: list = [audio_svc.extract_audio(video_path, audio_path)]
        if visual_mode == "scene":
            extract_tasks.append(
                video_svc.detect_scenes(video_path, frames_dir)
            )
        elif visual_mode == "all":
            scene_dir = os.path.join(work_dir, "scenes")
            extract_tasks.append(
                video_svc.extract_frames(video_path, interval, frames_dir)
            )
            extract_tasks.append(
                video_svc.detect_scenes(video_path, scene_dir)
            )
        else:
            extract_tasks.append(
                video_svc.extract_frames(video_path, interval, frames_dir)
            )

        extract_results = await asyncio.gather(*extract_tasks)
        audio_result = extract_results[0]

        if visual_mode == "all":
            # 合并固定间隔帧和场景帧，按时间戳排序去重
            interval_frames = extract_results[1]
            scene_frames = extract_results[2]
            seen_ts: set[float] = set()
            merged: list[tuple[float, str]] = []
            for ts, path in sorted(
                interval_frames + scene_frames, key=lambda x: x[0]
            ):
                if ts not in seen_ts:
                    merged.append((ts, path))
                    seen_ts.add(ts)
            frames = merged
        else:
            frames = extract_results[1]

        logger.info("任务 %s 音频和帧提取完成", task_id)

        # 50% — 转录 + OCR / 视觉描述
        await task_store.update(task_id, progress=50, message="正在识别内容")
        transcript = []
        visual = []
        descriptions = []

        if options.get("audio_transcription", True):
            trans_svc = TranscriptionService()
            language = options.get("language", settings.default_language)
            transcript = await trans_svc.transcribe(audio_path, language)

        # OCR 文字提取（ocr / scene / all 模式）
        if visual_mode != "description":
            ocr_svc = OCRService()
            prev_texts: list[str] = []
            for timestamp, frame_path in frames:
                texts = await ocr_svc.recognize(frame_path)
                if texts and texts != prev_texts:
                    visual.append({"timestamp": timestamp, "texts": texts})
                    prev_texts = texts

        # 视觉描述（description / all 模式）
        if visual_mode in ("description", "all"):
            vision_svc = VisionService()
            for timestamp, frame_path in frames:
                desc = await vision_svc.describe(frame_path)
                if desc:
                    descriptions.append({
                        "timestamp": timestamp, "description": desc,
                    })

        logger.info("任务 %s 内容识别完成", task_id)

        # 90% — 格式化结果
        await task_store.update(task_id, progress=90, message="正在生成结果")
        formatter = Formatter()
        result = formatter.to_json(
            video_info, transcript, visual, descriptions or None,
        )

        # 100% — 完成
        await task_store.update(
            task_id, status="completed", progress=100,
            message="处理完成", result=result,
        )
        logger.info("任务 %s 处理完成", task_id)

    except ServiceError as e:
        logger.error("任务 %s 服务异常 [%s]: %s", task_id, type(e).__name__, e)
        await task_store.update(
            task_id, status="failed", message="处理失败", error=str(e),
        )

    except Exception as e:
        logger.error("任务 %s 未知异常: %s", task_id, e)
        await task_store.update(
            task_id, status="failed", message="处理失败", error=str(e),
        )

    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
