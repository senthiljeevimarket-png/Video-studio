"""Ears: video/audio -> SRT captions with timestamps.

Usage:
  python transcribe.py my_video.mp4                 # auto-detect language
  python transcribe.py my_video.mp4 --lang ta       # Tamil
  python transcribe.py my_video.mp4 --model small   # better accuracy, slower
"""
import argparse
from pathlib import Path

from faster_whisper import WhisperModel


def srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("media", help="video or audio file")
    p.add_argument("--lang", default=None, help="language code, e.g. ta, en (default: auto)")
    p.add_argument("--model", default="base", help="tiny, base, small, medium")
    args = p.parse_args()

    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    segments, info = model.transcribe(args.media, language=args.lang, vad_filter=True)
    print(f"Language: {info.language} ({info.language_probability:.0%})")

    out = Path(args.media).with_suffix(".srt")
    with open(out, "w", encoding="utf-8") as f:
        for i, seg in enumerate(segments, start=1):
            f.write(f"{i}\n{srt_time(seg.start)} --> {srt_time(seg.end)}\n{seg.text.strip()}\n\n")
            print(f"[{srt_time(seg.start)}] {seg.text.strip()}")
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
