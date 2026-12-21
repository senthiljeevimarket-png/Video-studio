# Video-studio

Free tools to give a video workflow ears, eyes and a voice. Run in GitHub Codespaces.

## Setup (once per Codespace)
```
pip install -r requirements.txt
sudo apt-get install -y espeak-ng
```

## Ears: video to SRT captions
```
python transcribe.py my_video.mp4 --lang ta
```

## Eyes: frames from a video
```
python frames.py my_video.mp4 --every 1
```

## Voice: text to voiceover (English)
```
python voice.py "Hello world" -o hello.wav
```
