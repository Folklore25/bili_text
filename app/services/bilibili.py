import asyncio
import logging
import os

import yt_dlp

from app.core.exceptions import DownloadError

logger = logging.getLogger(__name__)


class BilibiliService:
    """B站视频下载服务"""

    FORMAT = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"

    async def get_video_info(self, url: str) -> dict:
        """获取视频元信息"""

        def _extract():
            opts = {"quiet": True, "no_warnings": True, "skip_download": True}
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
            return {
                "title": info.get("title", ""),
                "duration": info.get("duration", 0),
                "uploader": info.get("uploader", ""),
                "description": info.get("description", ""),
                "url": url,
            }

        try:
            logger.info("开始获取视频信息: %s", url)
            result = await asyncio.to_thread(_extract)
            logger.info(
                "视频信息获取完成: %s (时长 %ds)",
                result["title"],
                result["duration"],
            )
            return result
        except Exception as e:
            logger.error("获取视频信息失败: %s", e)
            raise DownloadError(f"获取视频信息失败: {e}") from e

    async def download_video(self, url: str, output_dir: str) -> str:
        """下载视频，返回文件路径"""

        def _download():
            os.makedirs(output_dir, exist_ok=True)
            output_template = os.path.join(output_dir, "%(id)s.%(ext)s")
            opts = {
                "format": self.FORMAT,
                "outtmpl": output_template,
                "quiet": True,
                "no_warnings": True,
                "merge_output_format": "mp4",
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = ydl.prepare_filename(info)
                # 合并后扩展名可能变为 .mp4
                base, _ = os.path.splitext(filename)
                mp4_path = base + ".mp4"
                return mp4_path if os.path.exists(mp4_path) else filename

        try:
            logger.info("开始下载视频: %s", url)
            path = await asyncio.to_thread(_download)
            logger.info("视频下载完成: %s", path)
            return path
        except Exception as e:
            logger.error("视频下载失败: %s", e)
            raise DownloadError(f"视频下载失败: {e}") from e
