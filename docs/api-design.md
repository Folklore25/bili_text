# API 设计

## 端点规划

### 1. 提交视频分析任务
```
POST /api/v1/video/analyze
Content-Type: application/json

{
  "url": "https://www.bilibili.com/video/BV1xx411c7XZ",
  "options": {
    "audio_transcription": true,
    "visual_analysis": "ocr",  // "ocr" | "description" | "scene" | "all"
    "frame_interval": 2.0,      // 截帧间隔（秒）
    "language": "zh"            // 语音识别语言
  }
}

Response:
{
  "task_id": "uuid-string",
  "status": "processing",
  "message": "任务已创建"
}
```

### 2. 查询任务状态
```
GET /api/v1/video/{task_id}/status

Response:
{
  "task_id": "uuid-string",
  "status": "completed",  // "pending" | "processing" | "completed" | "failed"
  "progress": 100,
  "message": "处理完成"
}
```

### 3. 获取分析结果
```
GET /api/v1/video/{task_id}/result?format=json

Response (format=json):
{
  "video_info": {...},
  "audio_transcript": [...],
  "visual_content": [...]
}

Response (format=text):
纯文本格式的内容...
```

## 输出格式

### 结构化格式（JSON）
```json
{
  "video_info": {
    "url": "https://...",
    "title": "视频标题",
    "duration": 300.5
  },
  "audio_transcript": [
    {
      "start": 0.0,
      "end": 3.5,
      "text": "大家好，欢迎来到..."
    }
  ],
  "visual_content": [
    {
      "timestamp": 5.0,
      "type": "ocr",
      "text": "第一章：引言"
    }
  ]
}
```

### 纯文本格式
```
视频标题：XXX
时长：5:00

[音频内容]
00:00 - 00:03 大家好，欢迎来到...
00:03 - 00:08 今天我们要讲解...

[画面内容]
00:05 第一章：引言
00:12 核心概念图示
```

## 使用示例

```python
import requests

# 1. 提交分析任务
response = requests.post(
    "http://localhost:8000/api/v1/video/analyze",
    json={
        "url": "https://www.bilibili.com/video/BV1xx411c7XZ",
        "options": {
            "audio_transcription": True,
            "visual_analysis": "ocr",
            "frame_interval": 2.0
        }
    }
)
task_id = response.json()["task_id"]

# 2. 查询任务状态
status = requests.get(f"http://localhost:8000/api/v1/video/{task_id}/status")
print(status.json())

# 3. 获取结果
result = requests.get(
    f"http://localhost:8000/api/v1/video/{task_id}/result",
    params={"format": "json"}
)
print(result.json())
```
