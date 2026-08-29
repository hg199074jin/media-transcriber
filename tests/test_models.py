import pytest

from media_transcriber.models import Segment


def test_segment_requires_nonempty_text_and_nonnegative_ordered_times():
    segment = Segment(start_ms=1000, end_ms=2500, text="你好")
    assert segment.duration_ms == 1500

    with pytest.raises(ValueError):
        Segment(start_ms=-1, end_ms=10, text="x")
    with pytest.raises(ValueError):
        Segment(start_ms=10, end_ms=5, text="x")
    with pytest.raises(ValueError):
        Segment(start_ms=0, end_ms=1, text=" ")
