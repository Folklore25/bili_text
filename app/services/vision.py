import base64
import logging
import mimetypes

import httpx

from app.core.config import get_settings
from app.core.exceptions import VisionError

logger = logging.getLogger(__name__)


class VisionService:
    """视觉内容描述服务（Anthropic Claude Vision）"""

    async def describe(self, image_path: str) -> str:
        """描述图片内容，返回文字描述"""
        settings = get_settings()

        if not settings.vision_api_key:
            raise VisionError("未配置 VISION_API_KEY")

        try:
            mime_type = mimetypes.guess_type(image_path)[0] or "image/jpeg"
            with open(image_path, "rb") as f:
                image_data = base64.standard_b64encode(f.read()).decode()

            url = f"{settings.vision_api_base_url}/v1/messages"
            headers = {
                "x-api-key": settings.vision_api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            }
            payload = {
                "model": settings.vision_model,
                "max_tokens": 300,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": mime_type,
                                    "data": image_data,
                                },
                            },
                            {"type": "text", "text": settings.vision_prompt},
                        ],
                    }
                ],
            }

            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(url, json=payload, headers=headers)
                resp.raise_for_status()

            data = resp.json()
            text = data["content"][0]["text"]
            logger.info("视觉描述完成: %s", image_path)
            return text

        except VisionError:
            raise
        except Exception as e:
            logger.error("视觉描述失败: %s - %s", image_path, e)
            raise VisionError(f"视觉描述失败: {e}") from e
