# 技术方案

## 音频转录方案（已实现）

使用火山引擎大模型录音文件极速版 API 进行语音转录：
- 端点：`https://openspeech.bytedance.com/api/v3/auc/bigmodel/recognize/flash`
- 认证：`X-Api-App-Key` + `X-Api-Access-Key` + `X-Api-Resource-Id`
- 输入：base64 编码的 WAV 音频（16kHz 单声道）
- 输出：带时间戳的 utterances 列表
- 超时：300s
- 错误处理：`TranscriptionError` 自定义异常

## 画面分析方案

### 方案 A：OCR 文字提取（已实现）
- 按固定时间间隔截取关键帧（默认 2 秒）
- 使用 EasyOCR 提取画面中的文字内容
- 置信度阈值过滤（默认 0.3）
- 适用于：PPT 演示、教学视频、字幕提取

### 方案 B：视觉内容描述（已实现）
- 使用火山引擎豆包视觉模型 Responses API 描述画面内容
- 图片 base64 编码发送，返回中文场景描述
- 支持自定义 prompt、模型名称、API 地址
- Pipeline `description` 模式：跳过 OCR，仅生成描述
- Pipeline `all` 模式：同时执行 OCR + 视觉描述

### 方案 C：场景检测（已实现）
- 使用帧差分算法（cv2.absdiff + 灰度均值）检测场景切换
- 每秒采样一帧进行比较，差异超过阈值则标记为场景切换点
- 首帧始终保留，后续仅保留场景变化帧
- 阈值可配置（`scene_change_threshold`，默认 30.0）
- Pipeline 支持三种模式：`ocr`（固定间隔）、`scene`（场景检测）、`all`（合并去重）

## 视频下载策略（已实现）
- 使用 yt-dlp 下载 B 站视频
- 格式：`bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best`
- 下载失败抛出 `DownloadError`
- 视频时长校验（`max_video_duration` 配置）

## 并发与资源管理（已实现）
- asyncio.Semaphore 控制并发任务数（默认 3）
- 任务 TTL 过期自动清理（默认 3600s）
- 后台任务跟踪 + 优雅关闭
- 临时文件 try/finally 自动清理

## 错误处理（已实现）
- 自定义异常体系：`ServiceError` 基类
  - `DownloadError` — yt-dlp 下载失败
  - `AudioExtractionError` — ffmpeg 失败
  - `TranscriptionError` — ASR API 失败
  - `FrameExtractionError` — cv2 失败
  - `OCRError` — EasyOCR 失败
  - `VisionError` — 视觉描述 API 失败
- Pipeline 统一捕获 `ServiceError`，记录具体异常类型
- cv2 资源 try/finally 保证释放
