# 开发指南

## 开发计划

### Phase 1: 项目初始化
- [x] 使用 uv 初始化项目
- [x] 配置 Python 3.14.3 环境
- [x] 创建项目结构
- [x] 配置 pyproject.toml 依赖

### Phase 2: 核心服务开发
- [x] Bilibili 视频下载服务（yt-dlp）
- [x] 音频提取（ffmpeg-python）和火山引擎 ASR 集成
- [x] OCR 服务实现（EasyOCR）
- [x] 视频帧提取服务（OpenCV）
- [x] 格式化输出服务（JSON + 纯文本）
- [x] 内存任务存储（TaskStore）
- [x] 处理流水线编排（Pipeline）
- [x] API 端点串联（POST/GET 完整工作）

### Phase 3: 健壮性与生产可用性
- [x] 统一日志模块（`app/core/logging.py`）
- [x] 自定义异常体系（`app/core/exceptions.py`）
- [x] URL 输入校验（Pydantic validator）
- [x] 视频时长校验（`max_video_duration` 生效）
- [x] 服务层 try/except + 自定义异常
- [x] cv2 资源泄漏修复（try/finally）
- [x] FastAPI lifespan 事件（日志初始化 + temp 目录创建）
- [x] 异常场景测试覆盖

### Phase 4: 并发控制、任务清理与容器化
- [x] 并发任务信号量控制（`max_concurrent_tasks`）
- [x] 任务 TTL 过期清理（`task_ttl_seconds`）
- [x] CORS 中间件（`cors_origins` 可配置）
- [x] 后台任务跟踪与优雅关闭
- [x] Dockerfile 容器化部署

### Phase 5: 输出质量优化
- [x] OCR 连续帧去重（相同文本只保留首次出现）
- [x] .dockerignore 文件
- [x] .env.example 补全新配置字段

### Phase 6: 场景检测
- [x] VideoService 场景检测方法（`detect_scenes`，帧差分算法）
- [x] Pipeline 支持 `visual_analysis` 模式切换（ocr/scene/all）
- [x] `scene_change_threshold` 配置项
- [x] 场景检测单元测试 + Pipeline 场景模式测试

### Phase 7: 视觉内容描述
- [x] VisionService（Anthropic Claude Vision API）
- [x] VisionError 自定义异常
- [x] Pipeline 支持 `description` 模式（跳过 OCR，调用 Vision API）
- [x] Formatter 支持 `scene_descriptions` 输出字段
- [x] `vision_api_key` / `vision_model` / `vision_prompt` 配置项
- [x] VisionService 单元测试 + Pipeline description 模式测试

## 测试策略

### 单元测试
- 每个服务模块独立测试
- Mock 外部 API 调用（火山引擎 ASR、yt-dlp、ffmpeg、cv2、EasyOCR）
- 测试覆盖率目标：80%+

### 集成测试
- 端到端流程测试
- 使用测试视频文件
- 验证输出格式正确性

## 配置管理

### 环境变量
```env
# .env
VOLCENGINE_APP_ID=your_app_id
VOLCENGINE_ACCESS_TOKEN=your_access_token
TEMP_DIR=./temp
MAX_VIDEO_DURATION=3600
DEFAULT_FRAME_INTERVAL=2.0
DEFAULT_LANGUAGE=zh
OCR_LANGUAGES=ch_sim,en
OCR_CONFIDENCE_THRESHOLD=0.3
SCENE_CHANGE_THRESHOLD=30.0
MAX_CONCURRENT_TASKS=3
TASK_TTL_SECONDS=3600
CORS_ORIGINS=*
```

### 配置类
```python
# app/core/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    volcengine_app_id: str = ""
    volcengine_access_token: str = ""
    temp_dir: str = "temp"
    max_video_duration: int = 3600
    default_frame_interval: float = 2.0
    default_language: str = "zh"
    max_concurrent_tasks: int = 3
    task_ttl_seconds: int = 3600
    cors_origins: str = "*"
    ocr_languages: str = "ch_sim,en"
    ocr_confidence_threshold: float = 0.3
    scene_change_threshold: float = 30.0

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}
```

## 部署

### 开发环境
```bash
uv init
uv python pin 3.14.3
uv add fastapi uvicorn[standard]
uv add yt-dlp ffmpeg-python opencv-python-headless httpx
uv add easyocr pydantic-settings python-dotenv
uv add --dev pytest pytest-asyncio
uv run uvicorn app.main:app --reload
```

### 生产环境
- 使用 Docker 容器化部署
- 配置 Nginx 反向代理
- 使用 Redis 作为任务队列
- 实现日志监控和告警
