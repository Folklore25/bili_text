import asyncio
from unittest.mock import patch, MagicMock

import numpy as np

from app.services.video import VideoService


def test_video_service_exists():
    service = VideoService()
    assert hasattr(service, "extract_frames")


def test_extract_frames():
    mock_cap = MagicMock()
    mock_cap.get.side_effect = lambda prop: {
        2: 30.0,  # CAP_PROP_FPS
        7: 300,   # CAP_PROP_FRAME_COUNT (10 seconds)
    }.get(prop, 0)
    mock_cap.read.return_value = (True, MagicMock())

    with patch("app.services.video.cv2") as mock_cv2, \
         patch("app.services.video.os.makedirs"):
        mock_cv2.VideoCapture.return_value = mock_cap
        mock_cv2.CAP_PROP_FPS = 2
        mock_cv2.CAP_PROP_FRAME_COUNT = 7
        mock_cv2.CAP_PROP_POS_FRAMES = 1

        service = VideoService()
        result = asyncio.run(
            service.extract_frames("/tmp/video.mp4", 2.0, "/tmp/frames")
        )

    assert len(result) > 0
    for timestamp, path in result:
        assert isinstance(timestamp, float)
        assert isinstance(path, str)
    mock_cap.release.assert_called_once()


def test_detect_scenes():
    """验证场景检测：首帧保留，差异大的帧保留，相似帧跳过"""
    # 模拟 3 秒视频，fps=30，共 90 帧，每秒采样一帧 (idx 0, 30, 60)
    frame_a = np.zeros((100, 100), dtype=np.uint8)       # 黑帧
    frame_b = np.full((100, 100), 200, dtype=np.uint8)   # 亮帧

    mock_cap = MagicMock()
    mock_cap.get.side_effect = lambda prop: {
        2: 30.0,   # CAP_PROP_FPS
        7: 90,     # CAP_PROP_FRAME_COUNT
    }.get(prop, 0)
    mock_cap.read.return_value = (True, MagicMock())

    # cvtColor 返回灰度帧：前两帧相似，第三帧不同
    gray_sequence = [frame_a.copy(), frame_a.copy(), frame_b.copy()]
    cvt_idx = [0]

    def mock_cvt(frame, code):
        idx = cvt_idx[0]
        cvt_idx[0] += 1
        return gray_sequence[idx]

    def mock_absdiff(a, b):
        return np.abs(a.astype(int) - b.astype(int)).astype(np.uint8)

    with patch("app.services.video.cv2") as mock_cv2, \
         patch("app.services.video.os.makedirs"):

        mock_cv2.VideoCapture.return_value = mock_cap
        mock_cv2.CAP_PROP_FPS = 2
        mock_cv2.CAP_PROP_FRAME_COUNT = 7
        mock_cv2.CAP_PROP_POS_FRAMES = 1
        mock_cv2.COLOR_BGR2GRAY = 6
        mock_cv2.cvtColor.side_effect = mock_cvt
        mock_cv2.absdiff.side_effect = mock_absdiff

        service = VideoService()
        result = asyncio.run(
            service.detect_scenes("/tmp/video.mp4", "/tmp/scenes", threshold=30.0)
        )

    # 首帧(0s) + 场景切换帧(2s)，中间相似帧(1s)被跳过
    assert len(result) == 2
    assert result[0][0] == 0.0   # 首帧时间戳
    assert result[1][0] == 2.0   # 第三帧时间戳 = 60/30
    mock_cap.release.assert_called_once()
