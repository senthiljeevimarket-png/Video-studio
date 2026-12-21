# Video-studio

Free pipeline: **script + images -> voiceover -> captions -> finished 1080x1920 Short.**
Runs in GitHub Codespaces. No paid tools.

## Setup (once per Codespace)
```
sudo apt-get install -y ffmpeg espeak-ng fonts-dejavu-core
python -m pip install -r requirements.txt
```

## Make a video
1. Make a folder `projects/my-video/` with:
   - `script.txt` - one scene per line. `**word**` = highlighted colour.
     Optional spoken text after `||`.
   - `assets/01.png`, `02.png` ... - one image per scene (make them in ChatGPT). Missing = plain background.
2. Run:
```
python make_video.py projects/my-video --theme cinematic
python make_video.py projects/my-video --theme cutout
```
3. Result: `projects/my-video/out/final.mp4` and `final.srt`.

Options:
- `--voice ta-IN-PallaviNeural` (Tamil female) / `ta-IN-ValluvarNeural` (Tamil male) / `en-IN-NeerjaNeural` (Indian English, default)
- `--voicefile my_voice.mp3` use your own recording instead
- `--silent` test the layout with no voice and no internet

Tip: write the spoken text in Tamil script (after `||`) when using a Tamil voice. A Tamil voice reading English letters sounds odd.

Example project: `projects/black-holes`.

## Other tools
| Script | What it does |
|---|---|
| `transcribe.py video.mp4 --lang ta` | video -> SRT captions (ears) |
| `frames.py video.mp4 --every 1` | pull frames from a video (eyes) |
| `voice.py "text" -o out.wav` | English voiceover with Kokoro |
