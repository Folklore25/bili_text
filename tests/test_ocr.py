import asyncio
from unittest.mock import patch, MagicMock

from app.services.ocr import OCRService


def test_ocr_service_exists():
    service = OCRService()
    assert hasattr(service, "recognize")


def test_recognize():
    mock_reader = MagicMock()
    mock_reader.readtext.return_value = [
        ([0, 0, 100, 100], "你好", 0.95),
        ([0, 0, 100, 100], "低置信度", 0.1),
        ([0, 0, 100, 100], "世界", 0.8),
    ]

    with patch("app.services.ocr._get_reader", return_value=mock_reader), \
         patch("app.services.ocr.get_settings") as mock_settings:
        mock_settings.return_value = MagicMock(ocr_confidence_threshold=0.3)

        service = OCRService()
        result = asyncio.run(service.recognize("/tmp/frame.jpg"))

    assert result == ["你好", "世界"]
    assert "低置信度" not in result
