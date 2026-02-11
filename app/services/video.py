import asyncio
import logging
import os

import cv2
import numpy as np

from app.core.config import get_settings
from app.core.exceptions import FrameExtractionError

logger = logging.getLogger(__name__)


class VideoService:
    """视频帧提取与场景检测服务"""

    async def extract_frames(
        self, video_path: str, interval: float = 2.0, output_dir: str = ""
    ) -> list[tuple[float, str]]:
        """按间隔提取关键帧，返回 (时间戳, 帧路径) 列表"""

        def _extract():
            os.makedirs(output_dir, exist_ok=True)
            cap = cv2.VideoCapture(video_path)
            try:
                fps = cap.get(cv2.CAP_PROP_FPS)
                total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                frame_interval = int(fps * interval)

                results: list[tuple[float, str]] = []
                frame_idx = 0

                while frame_idx < total_frames:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
                    ret, frame = cap.read()
                    if not ret:
                        break

                    timestamp = frame_idx / fps
                    filename = f"frame_{frame_idx:06d}.jpg"
                    filepath = os.path.join(output_dir, filename)
                    cv2.imwrite(filepath, frame)
                    results.append((timestamp, filepath))

                    frame_idx += frame_interval

                return results
            finally:
                cap.release()

        try:
            logger.info("开始截帧: %s (间隔 %.1fs)", video_path, interval)
            frames = await asyncio.to_thread(_extract)
            logger.info("截帧完成, 帧数量: %d", len(frames))
            return frames
        except Exception as e:
            logger.error("截帧失败: %s", e)
            raise FrameExtractionError(f"截帧失败: {e}") from e

    async def detect_scenes(
        self, video_path: str, output_dir: str = "",
        threshold: float | None = None,
    ) -> list[tuple[float, str]]:
        """检测场景切换点，返回 (时间戳, 帧路径) 列表"""
        if threshold is None:
            threshold = get_settings().scene_change_threshold

        def _detect():
            os.makedirs(output_dir, exist_ok=True)
            cap = cv2.VideoCapture(video_path)
            try:
                fps = cap.get(cv2.CAP_PROP_FPS)
                total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                if fps <= 0 or total_frames <= 0:
                    return []

                results: list[tuple[float, str]] = []
                prev_gray = None
                # 每秒采样一帧用于比较，减少计算量
                sample_interval = max(int(fps), 1)
                frame_idx = 0

                while frame_idx < total_frames:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
                    ret, frame = cap.read()
                    if not ret:
                        break

                    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

                    if prev_gray is None:
                        # 首帧始终保留
                        timestamp = frame_idx / fps
                        filepath = os.path.join(
                            output_dir, f"scene_{frame_idx:06d}.jpg"
                        )
                        cv2.imwrite(filepath, frame)
                        results.append((timestamp, filepath))
                    else:
                        diff = cv2.absdiff(prev_gray, gray)
                        score = float(np.mean(diff))
                        if score >= threshold:
                            timestamp = frame_idx / fps
                            filepath = os.path.join(
                                output_dir, f"scene_{frame_idx:06d}.jpg"
                            )
                            cv2.imwrite(filepath, frame)
                            results.append((timestamp, filepath))

                    prev_gray = gray
                    frame_idx += sample_interval

                return results
            finally:
                cap.release()

        try:
            logger.info("开始场景检测: %s (阈值 %.1f)", video_path, threshold)
            scenes = await asyncio.to_thread(_detect)
            logger.info("场景检测完成, 场景数量: %d", len(scenes))
            return scenes
        except Exception as e:
            logger.error("场景检测失败: %s", e)
            raise FrameExtractionError(f"场景检测失败: {e}") from e
