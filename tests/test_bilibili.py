import asyncio
from unittest.mock import patch, MagicMock

from app.services.bilibili import BilibiliService


def test_bilibili_service_exists():
    service = BilibiliService()
    assert hasattr(service, "download_video")
    assert hasattr(service, "get_video_info")


def test_get_video_info():
    mock_info = {
        "title": "测试视频",
        "duration": 120,
        "uploader": "测试UP",
        "description": "描述",
    }

    with patch("app.services.bilibili.yt_dlp.YoutubeDL") as mock_ydl_cls:
        mock_ydl = MagicMock()
        mock_ydl.extract_info.return_value = mock_info
        mock_ydl.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl.__exit__ = MagicMock(return_value=False)
        mock_ydl_cls.return_value = mock_ydl

        service = BilibiliService()
        result = asyncio.run(service.get_video_info("https://bilibili.com/video/BV1test"))

    assert result["title"] == "测试视频"
    assert result["duration"] == 120
    assert result["uploader"] == "测试UP"


def test_download_video():
    with patch("app.services.bilibili.yt_dlp.YoutubeDL") as mock_ydl_cls, \
         patch("app.services.bilibili.os.makedirs"), \
         patch("app.services.bilibili.os.path.exists", return_value=True):
        mock_ydl = MagicMock()
        mock_ydl.extract_info.return_value = {"id": "BV1test", "ext": "mp4"}
        mock_ydl.prepare_filename.return_value = "/tmp/BV1test.mp4"
        mock_ydl.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl.__exit__ = MagicMock(return_value=False)
        mock_ydl_cls.return_value = mock_ydl

        service = BilibiliService()
        result = asyncio.run(service.download_video("https://bilibili.com/video/BV1test", "/tmp"))

    assert result.endswith(".mp4")
