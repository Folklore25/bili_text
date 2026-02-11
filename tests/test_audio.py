import asyncio
from unittest.mock import patch, MagicMock

from app.services.audio import AudioService


def test_audio_service_exists():
    service = AudioService()
    assert hasattr(service, "extract_audio")


def test_extract_audio():
    with patch("app.services.audio.ffmpeg") as mock_ffmpeg:
        mock_stream = MagicMock()
        mock_ffmpeg.input.return_value = mock_stream
        mock_stream.output.return_value = mock_stream
        mock_stream.overwrite_output.return_value = mock_stream

        service = AudioService()
        result = asyncio.run(service.extract_audio("/tmp/video.mp4", "/tmp/audio.wav"))

    assert result == "/tmp/audio.wav"
    mock_ffmpeg.input.assert_called_once_with("/tmp/video.mp4")
    mock_stream.output.assert_called_once_with(
        "/tmp/audio.wav", acodec="pcm_s16le", ac=1, ar="16000"
    )
    mock_stream.run.assert_called_once_with(quiet=True)
