from media_transcriber.normalize import normalize_result


def test_normalize_result_supports_fun_asr_segment_timestamps_and_strips_control_tags():
    raw = [
        {"text": "<|zh|>第一段。", "timestamp": [[120, 1450]]},
        {"text": "第二段。", "start": 1500, "end": 2800},
    ]
    segments = normalize_result(raw)
    assert [(s.start_ms, s.end_ms, s.text) for s in segments] == [
        (120, 1450, "第一段。"),
        (1500, 2800, "第二段。"),
    ]
