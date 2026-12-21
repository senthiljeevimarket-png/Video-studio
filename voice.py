"""Voice: text/script -> voiceover WAV (English, Kokoro).

Usage:
  python voice.py "Hello, this is my voiceover" -o hello.wav
  python voice.py --file script.txt -o voiceover.wav --voice af_heart

Needs espeak-ng:  sudo apt-get install -y espeak-ng
Note: Kokoro is English-only. Tamil voice needs a different model.
"""
import argparse

import numpy as np
import soundfile as sf
from kokoro import KPipeline


def main():
    p = argparse.ArgumentParser()
    p.add_argument("text", nargs="?", help="text to speak")
    p.add_argument("--file", help="read the text from a file instead")
    p.add_argument("-o", "--out", default="voiceover.wav")
    p.add_argument("--voice", default="af_heart", help="e.g. af_heart, am_adam, bf_emma")
    p.add_argument("--speed", type=float, default=1.0)
    args = p.parse_args()

    text = open(args.file, encoding="utf-8").read() if args.file else args.text
    if not text:
        raise SystemExit("Give some text, or --file script.txt")

    pipeline = KPipeline(lang_code="a")  # 'a' = American English, 'b' = British
    chunks = [audio for _, _, audio in pipeline(text, voice=args.voice, speed=args.speed)]
    sf.write(args.out, np.concatenate(chunks), 24000)
    print(f"Saved: {args.out}")


if __name__ == "__main__":
    main()
