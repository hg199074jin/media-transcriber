from media_transcriber.formatter import FormatOptions, render_markdown
from media_transcriber.models import Segment


def test_formatter_creates_sparse_anchors_and_readable_paragraphs():
    segments = [
        Segment(0, 1000, "我们今天今天今天来看 Agent。"),
        Segment(610_000, 611_000, "下面介绍 Context Engineering。"),
    ]
    result = render_markdown("AI Agent课程", segments, FormatOptions(timestamp="10m"))
    assert result.startswith("---\ntitle: AI Agent课程")
    assert "## 00:00" in result
    assert "## 10:00" in result
    assert "今天今天今天" not in result
    assert "Speaker" not in result


def test_formatter_can_disable_timestamps():
    result = render_markdown(
        "课程",
        [Segment(0, 1000, "正文。")],
        FormatOptions(timestamp="none"),
    )
    assert "## " not in result
    assert "正文。" in result
