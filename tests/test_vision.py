import asyncio
from unittest.mock import patch, AsyncMock, MagicMock

from app.services.vision import VisionService


def test_vision_service_exists():
    service = VisionService()
    assert hasattr(service, "describe")


def test_describe_success():
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "output": [{"content": [{"type": "output_text", "text": "画面中是一个教学PPT"}]}]
    }
    mock_resp.raise_for_status = MagicMock()

    async def run():
        with patch("app.services.vision.get_settings") as mock_settings, \
             patch("app.services.vision.httpx.AsyncClient") as mock_client_cls, \
             patch("builtins.open", MagicMock()), \
             patch("app.services.vision.base64") as mock_b64:

            mock_settings.return_value.vision_api_key = "test-key"
            mock_settings.return_value.vision_model = "doubao-seed-1-6-vision-250815"
            mock_settings.return_value.vision_api_base_url = "https://ark.cn-beijing.volces.com/api/v3"
            mock_settings.return_value.vision_prompt = "描述画面"

            mock_b64.standard_b64encode.return_value.decode.return_value = "base64data"

            mock_client = AsyncMock()
            mock_client.post.return_value = mock_resp
            mock_client_cls.return_value.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            service = VisionService()
            result = await service.describe("/tmp/frame.jpg")

        assert result == "画面中是一个教学PPT"

    asyncio.run(run())


def test_describe_no_api_key():
    from app.core.exceptions import VisionError
    import pytest

    async def run():
        with patch("app.services.vision.get_settings") as mock_settings:
            mock_settings.return_value.vision_api_key = ""

            service = VisionService()
            try:
                await service.describe("/tmp/frame.jpg")
                assert False, "Should have raised VisionError"
            except VisionError as e:
                assert "VISION_API_KEY" in str(e)

    asyncio.run(run())
