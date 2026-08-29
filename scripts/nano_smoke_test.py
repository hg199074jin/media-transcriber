#!/usr/bin/env python3
"""Run the mandatory Fun-ASR-Nano smoke test on a short local audio file."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from media_transcriber.nano import NanoTranscriber


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path, help="1–2 minute local audio/WAV path")
    parser.add_argument("--device", choices=("auto", "mps", "cpu"), default="auto")
    parser.add_argument("--language", default="中文")
    args = parser.parse_args()
    if not args.audio.is_file():
        parser.error(f"input does not exist: {args.audio}")

    transcriber = NanoTranscriber(device=args.device)
    result = transcriber.transcribe(args.audio, language=args.language)
    text = result.result
    print(json.dumps(transcriber.runtime_metadata(), ensure_ascii=False, indent=2))
    print(json.dumps({"duration": result.duration_seconds, "text": text}, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
