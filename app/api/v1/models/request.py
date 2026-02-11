import re

from pydantic import BaseModel, Field, field_validator
from typing import Literal

_BILIBILI_URL_RE = re.compile(r"(bilibili\.com/video/|b23\.tv/)")


class AnalyzeOptions(BaseModel):
    audio_transcription: bool = True
    visual_analysis: Literal["ocr", "description", "scene", "all"] = "ocr"
    frame_interval: float = Field(default=2.0, gt=0)
    language: str = "zh"


class AnalyzeRequest(BaseModel):
    url: str
    options: AnalyzeOptions = Field(default_factory=AnalyzeOptions)

    @field_validator("url")
    @classmethod
    def validate_bilibili_url(cls, v: str) -> str:
        if not _BILIBILI_URL_RE.search(v):
            raise ValueError(
                "URL 必须包含 bilibili.com/video/ 或 b23.tv/"
            )
        return v
