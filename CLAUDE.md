# Bilibili 视频内容提取 API 项目

## 项目概述

模块化 FastAPI 后端服务，从 Bilibili 视频中提取音频（火山引擎大模型 ASR）和画面（EasyOCR + Claude Vision）内容，返回结构化和纯文本两种格式。

## 技术栈

- **运行时**: Python 3.14.3（uv 管理）
- **框架**: FastAPI
- **视频下载**: yt-dlp
- **视频处理**: ffmpeg-python, opencv-python-headless
- **音频转录**: 火山引擎大模型录音文件极速版 API
- **OCR**: EasyOCR
- **视觉描述**: Anthropic Claude Vision API
- **测试**: pytest

## 项目结构

```
bili_text/
├── pyproject.toml
├── .python-version
├── CLAUDE.md
├── Dockerfile
├── docs/                       # 详细文档
│   ├── api-design.md           # API 设计与输出格式
│   ├── technical-spec.md       # 技术方案与架构决策
│   └── development-guide.md    # 开发计划、测试、配置、部署
├── app/
│   ├── main.py                 # FastAPI 入口（lifespan + CORS）
│   ├── api/v1/
│   │   ├── endpoints/video.py  # 视频处理端点
│   │   └── models/             # 请求/响应模型
│   ├── core/
│   │   ├── config.py           # 配置管理
│   │   ├── dependencies.py     # 依赖注入
│   │   ├── exceptions.py       # 自定义异常
│   │   └── logging.py          # 统一日志配置
│   └── services/
│       ├── bilibili.py         # B站视频下载
│       ├── audio.py            # 音频处理
│       ├── video.py            # 画面处理
│       ├── ocr.py              # OCR 服务
│       ├── vision.py           # 视觉描述服务（Claude Vision）
│       ├── transcription.py    # 火山引擎 ASR 转录
│       ├── formatter.py        # 格式化输出
│       ├── task_store.py       # 内存任务存储（TTL 清理）
│       └── pipeline.py         # 处理流水线编排（并发控制）
├── tests/
└── temp/
```

## 开发规范

- 使用 `uv` 管理依赖和 Python 版本
- 测试使用 pytest，Mock 所有外部 API
- 异步优先，FastAPI 端点使用 async
- 临时文件用完即清理
- 配置通过 .env + pydantic-settings 管理
- 随时更新文档，通过文档实现长期记忆和管理开发进度
