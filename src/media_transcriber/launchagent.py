"""Generate the guarded macOS LaunchAgent definition."""


def build_launch_agent() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.local.media-transcriber</string>
  <key>ProgramArguments</key>
  <array>
    <string>/opt/homebrew/bin/uv</string>
    <string>run</string>
    <string>--directory</string>
    <string>/Volumes/ORICO/Projects/media-transcriber</string>
    <string>media-transcriber</string>
    <string>watch</string>
  </array>
  <key>WorkingDirectory</key><string>/Volumes/ORICO/Projects/media-transcriber</string>
  <key>RunAtLoad</key><true/>
  <key>StartInterval</key><integer>30</integer>
  <key>ThrottleInterval</key><integer>30</integer>
  <key>StandardOutPath</key><string>/Users/sandro/Library/Logs/media-transcriber/launchd.out.log</string>
  <key>StandardErrorPath</key><string>/Users/sandro/Library/Logs/media-transcriber/launchd.err.log</string>
</dict>
</plist>
"""
