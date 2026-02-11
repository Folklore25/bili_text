class ServiceError(Exception):
    """服务层基础异常"""


class DownloadError(ServiceError):
    """yt-dlp 下载失败"""


class AudioExtractionError(ServiceError):
    """ffmpeg 音频提取失败"""


class TranscriptionError(ServiceError):
    """火山引擎 ASR 转录失败"""


class FrameExtractionError(ServiceError):
    """cv2 帧提取失败"""


class OCRError(ServiceError):
    """EasyOCR 识别失败"""


class VisionError(ServiceError):
    """视觉描述 API 调用失败"""
