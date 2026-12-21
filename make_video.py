"""Make a vertical (1080x1920) Short from a script + images. 100% free tools.

Project folder layout:
  projects/my-video/
    script.txt        one scene per line (format below)
    assets/01.png     image for scene 1 (02.png, 03.png ...). Missing = plain background.

script.txt line format:
  Caption with a **red word**  ||  optional spoken text (if different)
  Lines starting with # are ignored.

Usage:
  python make_video.py projects/black-holes --theme cinematic
  python make_video.py projects/black-holes --theme cutout --voice ta-IN-PallaviNeural
  python make_video.py projects/black-holes --silent        # test without voice (no internet needed)
  python make_video.py projects/black-holes --voicefile my_voice.mp3   # your own voice for the whole video

Output: projects/my-video/out/final.mp4  (+ final.srt)
"""
import argparse
import asyncio
import re
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30

THEMES = {
    # bg = fallback background, text/hi = caption colours, y = caption centre (0-1), stroke = outline
    "cinematic": dict(bg=((8, 10, 24), (30, 22, 60)), text=(255, 255, 255), hi=(255, 214, 10),
                      stroke=(0, 0, 0), y=0.78, size=84),
    "cutout": dict(bg=((243, 243, 243), (225, 225, 228)), text=(20, 20, 20), hi=(226, 28, 36),
                   stroke=(255, 255, 255), y=0.14, size=96),
}

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
]


def load_font(size):
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("Command failed:\n" + " ".join(map(str, cmd)) + "\n" + r.stderr[-1500:])
    return r.stdout


def duration(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return float(out.strip())


def parse_script(path):
    scenes = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        caption, _, spoken = line.partition("||")
        caption, spoken = caption.strip(), spoken.strip()
        if not spoken:
            spoken = caption.replace("**", "")
        scenes.append((caption, spoken))
    return scenes


def tokens(caption):
    """'Two **monsters**. Now' -> [('Two', False), ('monsters', True), ('.', False)->attached, ...]
    Punctuation right after a highlighted word stays glued to it."""
    out = []
    for part in re.split(r"(\*\*.+?\*\*)", caption):
        hi = part.startswith("**") and part.endswith("**")
        words = part.strip("*").split()
        if not words:
            continue
        if not hi and out and not part[:1].isspace():  # e.g. the '.' in '**crash**.'
            first, words = words[0], words[1:]
            out[-1] = (out[-1][0] + first, out[-1][1])
        out.extend((w, hi) for w in words)
    return out


def render_caption(caption, theme, out_png):
    t = THEMES[theme]
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = load_font(t["size"])
    space = d.textlength(" ", font=font)
    max_w = W - 160

    lines, cur, cur_w = [], [], 0
    for word, hi in tokens(caption):
        w = d.textlength(word, font=font)
        if cur and cur_w + space + w > max_w:
            lines.append((cur, cur_w))
            cur, cur_w = [], 0
        cur.append((word, hi, w))
        cur_w += w + (space if len(cur) > 1 else 0)
    if cur:
        lines.append((cur, cur_w))

    line_h = int(t["size"] * 1.25)
    y = max(150, int(H * t["y"] - line_h * len(lines) / 2))
    for words, total in lines:
        x = (W - total) / 2
        for word, hi, w in words:
            d.text((x, y), word, font=font, fill=t["hi"] if hi else t["text"],
                   stroke_width=6, stroke_fill=t["stroke"])
            x += w + space
        y += line_h
    img.save(out_png)


def background(theme, asset, out_png):
    """Cover-crop the scene image to 1.2x the video size (room for the zoom), or draw a gradient."""
    bw, bh = int(W * 1.2), int(H * 1.2)
    if asset:
        im = Image.open(asset).convert("RGB")
        scale = max(bw / im.width, bh / im.height)
        im = im.resize((int(im.width * scale) + 1, int(im.height * scale) + 1), Image.LANCZOS)
        left, top = (im.width - bw) // 2, (im.height - bh) // 2
        im = im.crop((left, top, left + bw, top + bh))
    else:
        top_c, bot_c = THEMES[theme]["bg"]
        im = Image.new("RGB", (bw, bh))
        px = ImageDraw.Draw(im)
        for yy in range(bh):
            f = yy / bh
            px.line([(0, yy), (bw, yy)], fill=tuple(int(top_c[i] + (bot_c[i] - top_c[i]) * f) for i in range(3)))
    im.save(out_png)


def find_asset(folder, n):
    for ext in ("png", "jpg", "jpeg", "webp"):
        p = folder / f"{n:02d}.{ext}"
        if p.exists():
            return p
    return None


async def tts_all(scenes, voice, rate, tmp):
    import edge_tts  # imported here so --silent works without it
    files = []
    for i, (_, spoken) in enumerate(scenes, start=1):
        f = tmp / f"voice_{i:02d}.mp3"
        await edge_tts.Communicate(spoken, voice, rate=rate).save(str(f))
        files.append(f)
    return files


def srt_time(s):
    ms = int(round(s * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    sec, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{sec:02},{ms:03}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--theme", default="cinematic", choices=THEMES.keys())
    ap.add_argument("--voice", default="en-IN-NeerjaNeural",
                    help="edge-tts voice. Tamil: ta-IN-PallaviNeural / ta-IN-ValluvarNeural")
    ap.add_argument("--rate", default="+0%", help="voice speed, e.g. +20% faster, -10% slower")
    ap.add_argument("--silent", action="store_true", help="no voice, 2.5s per scene (for testing)")
    ap.add_argument("--voicefile", help="your own voice recording for the whole video")
    args = ap.parse_args()

    proj = Path(args.project)
    scenes = parse_script(proj / "script.txt")
    if not scenes:
        raise SystemExit("script.txt is empty")
    out_dir = proj / "out"
    tmp = out_dir / "tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)

    # --- 1. timing + voice
    voice_files = None
    if args.voicefile:
        total = duration(args.voicefile)
        durs = [total * len(c) / sum(len(x[0]) for x in scenes) for c, _ in scenes]  # split by text length
    elif args.silent:
        durs = [2.5] * len(scenes)
    else:
        voice_files = asyncio.run(tts_all(scenes, args.voice, args.rate, tmp))
        durs = [duration(f) + 0.15 for f in voice_files]

    # --- 2. one clip per scene
    clips = []
    for i, ((caption, _), dur) in enumerate(zip(scenes, durs), start=1):
        bg, cap = tmp / f"bg_{i:02d}.png", tmp / f"cap_{i:02d}.png"
        background(args.theme, find_asset(proj / "assets", i), bg)
        render_caption(caption, args.theme, cap)
        frames = max(1, int(round(dur * FPS)))
        clip = tmp / f"clip_{i:02d}.mp4"
        zoom = (f"zoompan=z='1+0.12*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                f":d={frames}:s={W}x{H}:fps={FPS}")
        fc = (f"[0:v]{zoom}[v];[1:v]format=rgba,fade=t=in:st=0.1:d=0.3:alpha=1[c];"
              f"[v][c]overlay=0:0:format=auto,format=yuv420p[out]")
        run(["ffmpeg", "-y", "-i", bg, "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", cap,
             "-filter_complex", fc, "-map", "[out]", "-t", f"{dur:.3f}", "-r", str(FPS),
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-an", clip])
        clips.append(clip)

    # --- 3. join clips
    listfile = tmp / "list.txt"
    listfile.write_text("".join(f"file '{c.resolve()}'\n" for c in clips))
    joined = tmp / "joined.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listfile, "-c", "copy", joined])

    # --- 4. audio
    final = out_dir / "final.mp4"
    if args.voicefile:
        run(["ffmpeg", "-y", "-i", joined, "-i", args.voicefile, "-map", "0:v", "-map", "1:a",
             "-c:v", "copy", "-c:a", "aac", "-shortest", final])
    elif voice_files:
        alist = tmp / "audio.txt"
        padded = []
        for i, (f, dur) in enumerate(zip(voice_files, durs), start=1):  # pad each line to its scene length
            p = tmp / f"pad_{i:02d}.wav"
            run(["ffmpeg", "-y", "-i", f, "-af", f"apad=whole_dur={dur:.3f}", "-ar", "44100", "-ac", "2", p])
            padded.append(p)
        alist.write_text("".join(f"file '{p.resolve()}'\n" for p in padded))
        voice_all = tmp / "voice_all.wav"
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", alist, "-c", "copy", voice_all])
        run(["ffmpeg", "-y", "-i", joined, "-i", voice_all, "-map", "0:v", "-map", "1:a",
             "-c:v", "copy", "-c:a", "aac", "-shortest", final])
    else:
        shutil.copy(joined, final)

    # --- 5. SRT
    t, rows = 0.0, []
    for i, ((caption, _), dur) in enumerate(zip(scenes, durs), start=1):
        rows.append(f"{i}\n{srt_time(t)} --> {srt_time(t + dur)}\n{caption.replace('**', '')}\n")
        t += dur
    (out_dir / "final.srt").write_text("\n".join(rows), encoding="utf-8")

    shutil.rmtree(tmp, ignore_errors=True)
    print(f"Done: {final}  ({sum(durs):.1f}s, {len(scenes)} scenes)")


if __name__ == "__main__":
    main()
