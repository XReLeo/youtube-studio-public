#!/usr/bin/env python
"""Contact sheet of a rendered video, so Claude (or you) can review it at a glance.

  python tools/sheet.py videos_personal/01-my-video/out/my-video.it.draft.mp4
  python tools/sheet.py VIDEO --every 1.5 --cols 4

Writes <video>.sheet.png (one or more pages) next to the build folder.
"""
import argparse
import json
import math
import subprocess
from pathlib import Path


def duration(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "json", str(p)], capture_output=True, text=True, check=True)
    return float(json.loads(r.stdout)["format"]["duration"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", type=Path)
    ap.add_argument("--every", type=float, default=2.0, help="seconds between frames")
    ap.add_argument("--cols", type=int, default=4)
    ap.add_argument("--rows", type=int, default=4)
    ap.add_argument("--width", type=int, default=480, help="thumbnail width")
    a = ap.parse_args()

    d = duration(a.video)
    n = max(1, int(d / a.every))
    per = a.cols * a.rows
    pages = math.ceil(n / per)
    stem = a.video.with_suffix("")
    out = []
    for i in range(pages):
        dst = Path(f"{stem}.sheet{i + 1}.png")
        vf = (f"fps=1/{a.every},scale={a.width}:-1,"
              f"drawtext=text='%{{pts\\:hms}}':x=6:y=6:fontsize=16:fontcolor=white:box=1:boxcolor=black@0.6,"
              f"tile={a.cols}x{a.rows}:padding=4:color=0x333333")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(i * per * a.every),
                        "-i", str(a.video), "-vf", vf, "-frames:v", "1", "-copyts", str(dst)],
                       check=True)
        out.append(dst)
    print("\n".join(map(str, out)))


if __name__ == "__main__":
    main()
