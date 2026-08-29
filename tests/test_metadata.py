from media_transcriber.metadata import build_metadata, dump_metadata


def test_metadata_contains_runtime_revisions_and_device(tmp_path):
    metadata = build_metadata(
        title="课程",
        source_filename="课程.mp4",
        source_type="video",
        duration_seconds=12.5,
        size_bytes=42,
        language="中文",
        itn=True,
        device={"requested": "auto", "actual": "mps"},
        runtime={"model_revision": "rev-a", "vad_model_revision": "rev-v"},
        glossary_name="ai",
        glossary_count=2,
    )
    assert metadata["transcription"]["model"] == "FunAudioLLM/Fun-ASR-Nano-2512"
    assert metadata["device"]["actual"] == "mps"
    assert metadata["runtime"]["model_revision"] == "rev-a"
    path = tmp_path / "metadata.yaml"
    dump_metadata(path, metadata)
    assert "status: success" in path.read_text(encoding="utf-8")


def test_metadata_records_the_configured_itn_value():
    metadata = build_metadata(
        title="课程",
        source_filename="课程.mp4",
        source_type="video",
        duration_seconds=12.5,
        size_bytes=42,
        language="中文",
        itn=False,
        device={"requested": "auto", "actual": "cpu"},
        runtime={},
        glossary_name=None,
        glossary_count=0,
    )

    assert metadata["transcription"]["itn"] is False
