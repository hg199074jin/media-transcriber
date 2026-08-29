from pathlib import Path

from media_transcriber.glossary import load_glossary


def test_load_glossary_merges_named_file_and_cli_words(tmp_path):
    (tmp_path / "ai.txt").write_text("Agent\nRAG\n", encoding="utf-8")
    glossary = load_glossary("ai", ["MPS", "Agent"], root=tmp_path)
    assert glossary.name == "ai"
    assert glossary.words == ["Agent", "RAG", "MPS"]
