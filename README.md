# Bilibili 视频内容提取 API

从 Bilibili 视频中提取语音转录（火山引擎 ASR）和画面内容（OCR / 豆包视觉模型描述），返回结构化 JSON 或纯文本。

## 快速开始

### 环境要求

- Python 3.14+
- [uv](https://docs.astral.sh/uv/) 包管理器
- ffmpeg（系统级安装）

### 本地部署

```bash
# 1. 克隆项目并进入目录
cd bili_text

# 2. 复制环境变量配置
cp .env.example .env
# 编辑 .env，填入必要的 API 密钥（见下方「环境变量」章节）

# 3. 安装依赖
uv sync

# 4. 启动服务
uv run uvicorn app.main:app --reload
```

服务启动后：
- API 地址：`http://localhost:8000`
- 前端界面：`http://localhost:8000/`（浏览器打开）
- API 文档：`http://localhost:8000/docs`（Swagger UI）
- 健康检查：`GET http://localhost:8000/health`

### Docker 部署

```bash
docker build -t bili-text .
docker run -d -p 8000:8000 --env-file .env bili-text
```

## 环境变量

在 `.env` 文件中配置，所有字段均有默认值，按需填写。

### 必填（按功能）

| 变量 | 说明 | 使用场景 |
|------|------|----------|
| `VOLCENGINE_APP_ID` | 火山引擎应用 ID | 语音转录（`audio_transcription: true`） |
| `VOLCENGINE_ACCESS_TOKEN` | 火山引擎访问令牌 | 语音转录 |
| `VISION_API_KEY` | 火山引擎 ARK API Key | 画面描述（`visual_analysis: "description"` 或 `"all"`） |

> 如果只使用 OCR 文字提取，不需要填任何 API 密钥。

### 可选

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `DEBUG` | `false` | 开启 DEBUG 日志 |
| `TEMP_DIR` | `temp` | 临时文件目录 |
| `MAX_VIDEO_DURATION` | `3600` | 最大视频时长（秒），超过则拒绝处理 |
| `DEFAULT_FRAME_INTERVAL` | `2.0` | 默认截帧间隔（秒） |
| `DEFAULT_LANGUAGE` | `zh` | 默认语音识别语言 |
| `OCR_LANGUAGES` | `ch_sim,en` | EasyOCR 识别语言 |
| `OCR_CONFIDENCE_THRESHOLD` | `0.3` | OCR 置信度阈值，低于此值的结果被过滤 |
| `SCENE_CHANGE_THRESHOLD` | `30.0` | 场景检测灵敏度（帧差分均值阈值，越小越敏感） |
| `VISION_MODEL` | `doubao-seed-1-6-vision-250815` | 豆包视觉模型名称 |
| `VISION_API_BASE_URL` | `https://ark.cn-beijing.volces.com/api/v3` | Vision API 地址 |
| `VISION_PROMPT` | （中文描述提示词） | 发送给 Vision API 的提示词 |
| `MAX_CONCURRENT_TASKS` | `3` | 最大并发处理任务数 |
| `TASK_TTL_SECONDS` | `3600` | 已完成任务保留时间（秒），过期自动清理 |
| `CORS_ORIGINS` | `*` | CORS 允许的来源，多个用逗号分隔 |

### 火山引擎 API 密钥申请

所有 API 服务均来自[火山引擎](https://www.volcengine.com/)，需先注册账号并完成实名认证。

#### 语音识别（ASR）— 获取 `VOLCENGINE_APP_ID` 和 `VOLCENGINE_ACCESS_TOKEN`

1. 打开[豆包语音控制台 - 应用管理](https://console.volcengine.com/speech/app)，首次进入需同意服务条款并开通服务
2. 点击「创建应用」，填写应用名称，在「接入能力」中勾选「录音文件识别大模型 — 录音文件识别大模型极速版」
3. 创建成功后，应用列表中的 `appkey` 即为 `VOLCENGINE_APP_ID`
4. 点击应用进入详情，在「服务鉴权」区域复制 `Access Token` 即为 `VOLCENGINE_ACCESS_TOKEN`

> 每个账号最多 10 个应用，创建后有免费试用额度。超出后按量计费 4.5 元/小时。

#### 豆包视觉模型 — 获取 `ARK_API_KEY`

1. 打开[火山方舟控制台](https://console.volcengine.com/ark)，首次进入需同意服务条款
2. 左侧导航栏点击「API Key 管理」→「创建 API Key」，创建后立即复制保存（仅显示一次），即为 `ARK_API_KEY`
3. 默认使用 `doubao-seed-1-6-vision-250815` 模型，可通过 `ARK_API_KEY` 环境变量切换其他视觉模型

> 每个模型赠送 50 万 tokens 免费额度。

## API 接口

基础路径：`/api/v1/video`

### 1. 提交分析任务

```
POST /api/v1/video/analyze
Content-Type: application/json
```

请求体：

```json
{
  "url": "https://www.bilibili.com/video/BV1xx411c7XZ",
  "options": {
    "audio_transcription": true,
    "visual_analysis": "ocr",
    "frame_interval": 2.0,
    "language": "zh"
  }
}
```

字段说明：

| 字段 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `url` | string | （必填） | Bilibili 视频链接，必须包含 `bilibili.com/video/` 或 `b23.tv/` |
| `options.audio_transcription` | bool | `true` | 是否启用语音转录（需要火山引擎密钥） |
| `options.visual_analysis` | string | `"ocr"` | 画面分析模式，见下方说明 |
| `options.frame_interval` | float | `2.0` | 截帧间隔（秒），仅 `ocr` 和 `all` 模式生效 |
| `options.language` | string | `"zh"` | 语音识别语言 |

`visual_analysis` 模式：

| 值 | 说明 | 需要的密钥 |
|----|------|-----------|
| `"ocr"` | 固定间隔截帧 + EasyOCR 文字提取 | 无 |
| `"scene"` | 场景切换检测 + OCR 文字提取 | 无 |
| `"description"` | 固定间隔截帧 + 豆包视觉模型画面描述 | `VISION_API_KEY` |
| `"all"` | 固定间隔 + 场景检测合并截帧，同时执行 OCR 和视觉描述 | `VISION_API_KEY` |

响应：

```json
{
  "task_id": "a1b2c3d4-...",
  "status": "pending",
  "message": "任务已创建"
}
```

### 2. 查询任务状态

```
GET /api/v1/video/{task_id}/status
```

响应：

```json
{
  "task_id": "a1b2c3d4-...",
  "status": "processing",
  "progress": 50,
  "message": "正在识别内容"
}
```

`status` 取值：`pending` → `processing` → `completed` / `failed`

`progress` 含义：10% 下载 → 30% 提取音频和画面 → 50% 识别内容 → 90% 生成结果 → 100% 完成

### 3. 获取分析结果

```
GET /api/v1/video/{task_id}/result?format=json
GET /api/v1/video/{task_id}/result?format=text
```

`format` 参数：`json`（默认）或 `text`（纯文本）。

JSON 响应示例：

```json
{
  "video_info": {
    "title": "视频标题",
    "duration": 300,
    "uploader": "UP主名称",
    "description": "视频简介",
    "url": "https://www.bilibili.com/video/BV..."
  },
  "audio_transcript": [
    { "start": 0.0, "end": 3.5, "text": "大家好，欢迎来到..." },
    { "start": 3.5, "end": 8.2, "text": "今天我们要讲解..." }
  ],
  "visual_content": [
    { "timestamp": 0.0, "texts": ["第一章：引言"] },
    { "timestamp": 6.0, "texts": ["核心概念图示", "关键词：API"] }
  ],
  "scene_descriptions": [
    { "timestamp": 0.0, "description": "一个人站在白板前，白板上写着课程标题" },
    { "timestamp": 15.0, "description": "屏幕切换到代码编辑器，显示 Python 代码" }
  ]
}
```

> `visual_content` 在 `ocr` / `scene` / `all` 模式下存在。
> `scene_descriptions` 仅在 `description` / `all` 模式下存在。

## 调用示例

### curl

```bash
# 提交任务（仅 OCR，不需要任何 API 密钥）
curl -X POST http://localhost:8000/api/v1/video/analyze \
  -H "Content-Type: application/json" \
  -d '{"url":"https://www.bilibili.com/video/BV1xx411c7XZ","options":{"audio_transcription":false}}'

# 查询状态
curl http://localhost:8000/api/v1/video/{task_id}/status

# 获取 JSON 结果
curl http://localhost:8000/api/v1/video/{task_id}/result?format=json

# 获取纯文本结果
curl http://localhost:8000/api/v1/video/{task_id}/result?format=text
```

### Python

```python
import time
import httpx

BASE = "http://localhost:8000/api/v1/video"

# 1. 提交任务
resp = httpx.post(f"{BASE}/analyze", json={
    "url": "https://www.bilibili.com/video/BV1xx411c7XZ",
    "options": {
        "audio_transcription": True,
        "visual_analysis": "ocr",
        "frame_interval": 2.0,
    }
})
task_id = resp.json()["task_id"]

# 2. 轮询状态
while True:
    status = httpx.get(f"{BASE}/{task_id}/status").json()
    print(f"[{status['progress']}%] {status['message']}")
    if status["status"] in ("completed", "failed"):
        break
    time.sleep(2)

# 3. 获取结果
if status["status"] == "completed":
    result = httpx.get(f"{BASE}/{task_id}/result").json()
    print(result)
```

## 测试

```bash
# 运行全部测试
uv run python -m pytest tests/ -v

# 运行单个测试文件
uv run python -m pytest tests/test_pipeline.py -v
```

所有外部依赖（yt-dlp、ffmpeg、火山引擎 ASR、EasyOCR、豆包视觉模型 API）均已 Mock，测试无需网络和 API 密钥。

## 项目结构

```
bili_text/
├── app/
│   ├── main.py                    # FastAPI 入口、lifespan、CORS、静态文件
│   ├── api/v1/
│   │   ├── endpoints/video.py     # 3 个 API 端点
│   │   └── models/                # Pydantic 请求/响应模型
│   ├── core/
│   │   ├── config.py              # 环境变量配置（pydantic-settings）
│   │   ├── exceptions.py          # 自定义异常体系
│   │   └── logging.py             # 统一日志配置
│   └── services/
│       ├── bilibili.py            # yt-dlp 视频下载 + 元信息获取
│       ├── audio.py               # ffmpeg 音频提取
│       ├── video.py               # OpenCV 截帧 + 场景检测
│       ├── transcription.py       # 火山引擎 ASR 语音转录
│       ├── ocr.py                 # EasyOCR 文字识别
│       ├── vision.py              # 豆包视觉模型画面描述
│       ├── formatter.py           # JSON / 纯文本格式化输出
│       ├── task_store.py          # 内存任务存储（TTL 自动清理）
│       └── pipeline.py            # 处理流水线（并发控制 + 模式分发）
├── static/index.html              # 简易测试前端
├── tests/                         # 45 个单元测试
├── Dockerfile
├── .env.example
└── pyproject.toml
```
