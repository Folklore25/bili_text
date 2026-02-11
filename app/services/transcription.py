import base64
import logging
import uuid

import httpx

from app.core.config import get_settings
from app.core.exceptions import TranscriptionError

logger = logging.getLogger(__name__)

ASR_URL = "https://openspeech.bytedance.com/api/v3/auc/bigmodel/recognize/flash"


class TranscriptionService:
    """火山引擎大模型语音转录服务"""

    async def transcribe(
        self, audio_path: str, language: str = "zh"
    ) -> list[dict]:
        """转录音频，返回 [{start, end, text}, ...]（秒）"""
        settings = get_settings()

        try:
            logger.info("开始转录音频: %s", audio_path)

            with open(audio_path, "rb") as f:
                audio_data = base64.b64encode(f.read()).decode()

            headers = {
                "X-Api-App-Key": settings.volcengine_app_id,
                "X-Api-Access-Key": settings.volcengine_access_token,
                "X-Api-Resource-Id": "volc.bigasr.auc_turbo",
                "X-Api-Request-Id": str(uuid.uuid4()),
                "X-Api-Sequence": "-1",
                "Content-Type": "application/json",
            }

            payload = {
                "user": {"uid": settings.volcengine_app_id},
                "audio": {"data": audio_data},
                "request": {"model_name": "bigmodel"},
            }

            async with httpx.AsyncClient(timeout=300.0) as client:
                resp = await client.post(ASR_URL, json=payload, headers=headers)
                resp.raise_for_status()

            data = resp.json()
            logger.debug("ASR 响应: %s", data)
            utterances = data.get("result", {}).get("utterances", [])

            result = [
                {
                    "start": u["start_time"] / 1000,
                    "end": u["end_time"] / 1000,
                    "text": u["text"],
                }
                for u in utterances
            ]

            logger.info("转录完成, utterance 数量: %d", len(result))
            return result

        except Exception as e:
            logger.error("转录失败: %s", e)
            raise TranscriptionError(f"转录失败: {e}") from e
