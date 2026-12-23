"""Add a free edge-tts voice to a finished animation, fitting each scene to its voice line.

Project folder needs: script.txt (one line per scene), animation.mp4, scenes.json (scene lengths, seconds).
  python add_voice.py projects/market-fall --voice ta-IN-ValluvarNeural --rate +15%
  python add_voice.py projects/market-fall --test   # stand-in tones, no internet needed
"""
import argparse, asyncio, json, shutil
from pathlib import Path
from make_video import FPS, duration, parse_script, run, tts_all


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--voice", default="ta-IN-ValluvarNeural")
    ap.add_argument("--rate", default="+15%")
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()
    proj = Path(args.project)
    scenes = parse_script(proj / "script.txt")
    lengths = json.loads((proj / "scenes.json").read_text())
    if len(scenes) != len(lengths):
        raise SystemExit(f"script.txt has {len(scenes)} lines, scenes.json has {len(lengths)}")
    out = proj / "out"
    tmp = out / "tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)

    if args.test:
        voices = []
        for i, d in enumerate(lengths):
            f = tmp / f"voice_{i}.wav"
            run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"sine=duration={d * (0.6 + 0.15 * i):.2f}", f])
            voices.append(f)
    else:
        voices = asyncio.run(tts_all(scenes, args.voice, args.rate, tmp))

    parts, start = [], 0.0
    for i, (voice, old) in enumerate(zip(voices, lengths)):
        # long enough for the line, never faster than 1.25x the original animation
        frames = round(max(duration(voice) + 0.25, old * 0.8) * FPS)
        new = frames / FPS
        part = tmp / f"part_{i}.mkv"
        run(["ffmpeg", "-y", "-ss", f"{start:.3f}", "-t", f"{old:.3f}", "-i", proj / "animation.mp4", "-i", voice,
             "-filter_complex",
             f"[0:v]setpts=(PTS-STARTPTS)*{new / old:.6f},fps={FPS},tpad=stop_mode=clone:stop_duration=1,"
             f"trim=end_frame={frames}[v];[1:a]aresample=44100,apad,atrim=duration={new:.6f}[a]",
             "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
             "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "-ac", "2", part])
        parts.append(part)
        start += old

    listfile = tmp / "list.txt"
    listfile.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    final = out / "final.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listfile, "-c:v", "copy", "-c:a", "aac",
         "-movflags", "+faststart", final])
    shutil.rmtree(tmp)
    print(f"Done: {final} ({duration(final):.1f}s)")


if __name__ == "__main__":
    main()
