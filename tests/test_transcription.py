import asyncio
from unittest.mock import patch, MagicMock, AsyncMock

from app.services.transcription import TranscriptionService


def test_transcription_service_exists():
    service = TranscriptionService()
    assert hasattr(service, "transcribe")


def test_transcribe():
    mock_response_data = {
        "result": {
            "utterances": [
                {"start_time": 0, "end_time": 5000, "text": "你好世界"},
                {"start_time": 5000, "end_time": 10000, "text": "测试语音"},
            ]
        }
    }

    mock_response = MagicMock()
    mock_response.json.return_value = mock_response_data
    mock_response.raise_for_status = MagicMock()

    async def run():
        mock_file = MagicMock()
        mock_file.__enter__ = MagicMock(return_value=mock_file)
        mock_file.__exit__ = MagicMock(return_value=False)
        mock_file.read.return_value = b"fake audio data"

        with patch("app.services.transcription.get_settings") as mock_settings, \
             patch("app.services.transcription.httpx.AsyncClient") as mock_client_cls, \
             patch("builtins.open", return_value=mock_file):

            mock_settings.return_value = MagicMock(
                volcengine_app_id="test_app",
                volcengine_access_token="test_token",
            )

            mock_client = AsyncMock()
            mock_client.post.return_value = mock_response
            mock_client.__aenter__ = AsyncMock(return_value=mock_client)
            mock_client.__aexit__ = AsyncMock(return_value=False)
            mock_client_cls.return_value = mock_client

            service = TranscriptionService()
            result = await service.transcribe("/tmp/audio.wav")

        assert len(result) == 2
        assert result[0]["start"] == 0.0
        assert result[0]["end"] == 5.0
        assert result[0]["text"] == "你好世界"
        assert result[1]["start"] == 5.0

    asyncio.run(run())
