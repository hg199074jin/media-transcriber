from media_transcriber.launchagent import build_launch_agent


def test_launchagent_uses_absolute_uv_and_interval_retries():
    plist = build_launch_agent()
    assert "/opt/homebrew/bin/uv" in plist
    assert "/Volumes/ORICO/Projects/media-transcriber" in plist
    assert "StartInterval" in plist and "30" in plist
    assert "KeepAlive" not in plist
    assert "/dev/null" in plist
