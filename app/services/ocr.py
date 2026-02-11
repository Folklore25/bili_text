import asyncio
import logging

import easyocr

from app.core.config import get_settings
from app.core.exceptions import OCRError

logger = logging.getLogger(__name__)

_reader: easyocr.Reader | None = None


def _get_reader() -> easyocr.Reader:
    global _reader
    if _reader is None:
        settings = get_settings()
        languages = settings.ocr_languages.split(",")
        try:
            _reader = easyocr.Reader(languages, gpu=True)
            logger.info("OCR 使用 GPU 加速")
        except Exception:
            _reader = easyocr.Reader(languages, gpu=False)
            logger.info("GPU 不可用，OCR 回退到 CPU")
    return _reader


class OCRService:
    """OCR 文字识别服务"""

    async def recognize(self, image_path: str) -> list[str]:
        """识别图片中的文字，返回文本列表"""
        settings = get_settings()
        threshold = settings.ocr_confidence_threshold

        def _recognize():
            reader = _get_reader()
            results = reader.readtext(image_path)
            return [text for _, text, conf in results if conf >= threshold]

        try:
            texts = await asyncio.to_thread(_recognize)
            logger.info("OCR 识别完成: %s, 结果数量: %d", image_path, len(texts))
            return texts
        except Exception as e:
            logger.error("OCR 识别失败: %s - %s", image_path, e)
            raise OCRError(f"OCR 识别失败: {e}") from e
