from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "Bilibili 视频内容提取 API"
    debug: bool = False

    # 火山引擎 ASR
    volcengine_app_id: str = ""
    volcengine_access_token: str = ""

    # 临时文件目录
    temp_dir: str = "temp"

    # 默认处理参数
    default_frame_interval: float = 2.0
    default_language: str = "zh"
    max_video_duration: int = 3600

    # 并发与任务管理
    max_concurrent_tasks: int = 3
    task_ttl_seconds: int = 3600

    # CORS
    cors_origins: str = "*"

    # OCR 配置
    ocr_languages: str = "ch_sim,en"
    ocr_confidence_threshold: float = 0.3

    # 场景检测
    scene_change_threshold: float = 30.0

    # 视觉描述 (火山引擎豆包视觉模型，Responses API)
    vision_api_key: str = ""
    vision_model: str = "doubao-seed-1-6-vision-250815"
    vision_api_base_url: str = "https://ark.cn-beijing.volces.com/api/v3"
    vision_prompt: str = "请用中文简要描述这个视频画面的内容，包括场景、人物、文字等关键信息。"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
