from app.services.formatter import Formatter


def test_format_timestamp():
    assert Formatter._format_timestamp(0) == "00:00"
    assert Formatter._format_timestamp(61) == "01:01"
    assert Formatter._format_timestamp(3661) == "61:01"
    assert Formatter._format_timestamp(30.5) == "00:30"


def test_to_json():
    f = Formatter()
    video_info = {"title": "测试视频", "duration": 120}
    transcript = [{"start": 0.0, "end": 5.0, "text": "你好"}]
    visual = [{"timestamp": 2.0, "texts": ["标题"]}]

    result = f.to_json(video_info, transcript, visual)

    assert result["video_info"] == video_info
    assert len(result["audio_transcript"]) == 1
    assert result["audio_transcript"][0]["text"] == "你好"
    assert len(result["visual_content"]) == 1
    assert result["visual_content"][0]["texts"] == ["标题"]


def test_to_json_empty():
    f = Formatter()
    result = f.to_json({"title": "空视频"}, [], [])
    assert result["audio_transcript"] == []
    assert result["visual_content"] == []


def test_to_text():
    f = Formatter()
    video_info = {"title": "测试视频", "duration": 125}
    transcript = [{"start": 0.0, "end": 5.0, "text": "你好世界"}]
    visual = [{"timestamp": 10.0, "texts": ["第一行", "第二行"]}]

    text = f.to_text(video_info, transcript, visual)

    assert "标题：测试视频" in text
    assert "时长：02:05" in text
    assert "[00:00] 你好世界" in text
    assert "[00:10] 第一行 | 第二行" in text


def test_to_text_empty():
    f = Formatter()
    text = f.to_text({"title": "空", "duration": 0}, [], [])
    assert "标题：空" in text
    assert "语音内容" not in text
    assert "画面文字" not in text
