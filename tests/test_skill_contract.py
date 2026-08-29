from pathlib import Path


SKILL = Path("/Users/sandro/.agents/skills/media-transcriber/SKILL.md")


def test_user_skill_contract_exists_and_preserves_safety_boundaries():
    text = SKILL.read_text(encoding="utf-8")
    assert "name: media-transcriber" in text
    assert "media-transcriber doctor" in text
    assert "--force" in text
    assert "不得删除、移动或覆盖源媒体" in text
    assert "不得自动安装" in text
    assert "--model" not in text
    for extension in (".mkv", ".avi", ".wav", ".flac", ".aac"):
        assert extension in text
