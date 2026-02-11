import asyncio
import logging

import ffmpeg

from app.core.exceptions import AudioExtractionError

logger = logging.getLogger(__name__)


class AudioService:
    """音频提取与处理服务"""

    async def extract_audio(self, video_path: str, output_path: str) -> str:
        """从视频中提取音频，输出 16kHz 单声道 WAV"""

        def _extract():
            (
                ffmpeg.input(video_path)
                .output(output_path, acodec="pcm_s16le", ac=1, ar="16000")
                .overwrite_output()
                .run(quiet=True)
            )
            return output_path

        try:
            logger.info("开始提取音频: %s", video_path)
            result = await asyncio.to_thread(_extract)
            logger.info("音频提取完成: %s", output_path)
            return result
        except Exception as e:
            logger.error("音频提取失败: %s", e)
            raise AudioExtractionError(f"音频提取失败: {e}") from e
