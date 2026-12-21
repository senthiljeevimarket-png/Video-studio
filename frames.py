"""Eyes: pull frames out of a video so they can be looked at or edited.

Usage:
  python frames.py my_video.mp4                # one frame every 1 second
  python frames.py my_video.mp4 --every 0.5    # one frame every 0.5 seconds
Frames are saved in a folder named <video>_frames/
"""
import argparse
from pathlib import Path

import cv2


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--every", type=float, default=1.0, help="seconds between frames")
    args = p.parse_args()

    cap = cv2.VideoCapture(args.video)
    if not cap.isOpened():
        raise SystemExit(f"Cannot open {args.video}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    step = max(1, int(round(fps * args.every)))
    out_dir = Path(args.video).with_name(Path(args.video).stem + "_frames")
    out_dir.mkdir(exist_ok=True)

    idx = saved = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % step == 0:
            t = idx / fps
            cv2.imwrite(str(out_dir / f"frame_{saved:04d}_{t:07.2f}s.jpg"), frame)
            saved += 1
        idx += 1
    cap.release()
    print(f"Saved {saved} frames in {out_dir}")


if __name__ == "__main__":
    main()
