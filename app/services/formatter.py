class Formatter:
    """格式化输出服务"""

    @staticmethod
    def _format_timestamp(seconds: float) -> str:
        """将秒数格式化为 MM:SS"""
        minutes = int(seconds) // 60
        secs = int(seconds) % 60
        return f"{minutes:02d}:{secs:02d}"

    def to_json(
        self, video_info: dict, transcript: list, visual: list,
        descriptions: list | None = None,
    ) -> dict:
        """生成结构化 JSON 输出"""
        result = {
            "video_info": video_info,
            "audio_transcript": [
                {"start": seg["start"], "end": seg["end"], "text": seg["text"]}
                for seg in transcript
            ],
            "visual_content": [
                {"timestamp": item["timestamp"], "texts": item["texts"]}
                for item in visual
            ],
        }
        if descriptions:
            result["scene_descriptions"] = [
                {"timestamp": d["timestamp"], "description": d["description"]}
                for d in descriptions
            ]
        return result

    def to_text(
        self, video_info: dict, transcript: list, visual: list,
        descriptions: list | None = None,
    ) -> str:
        """生成纯文本输出"""
        lines: list[str] = []

        title = video_info.get("title", "未知")
        duration = video_info.get("duration", 0)
        lines.append(f"标题：{title}")
        lines.append(f"时长：{self._format_timestamp(duration)}")
        lines.append("")

        if transcript:
            lines.append("=== 语音内容 ===")
            for seg in transcript:
                ts = self._format_timestamp(seg["start"])
                lines.append(f"[{ts}] {seg['text']}")
            lines.append("")

        if visual:
            lines.append("=== 画面文字 ===")
            for item in visual:
                ts = self._format_timestamp(item["timestamp"])
                text = " | ".join(item["texts"])
                lines.append(f"[{ts}] {text}")
            lines.append("")

        if descriptions:
            lines.append("=== 画面描述 ===")
            for d in descriptions:
                ts = self._format_timestamp(d["timestamp"])
                lines.append(f"[{ts}] {d['description']}")
            lines.append("")

        return "\n".join(lines)
