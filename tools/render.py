#!/usr/bin/env python
"""Render a video: every scene in video.yaml, in order, then concatenate.

  python tools/render.py videos_personal/01-my-video              # draft, it, teleprompter on
  python tools/render.py videos_personal/01-my-video --final      # 1080p60, no teleprompter
  python tools/render.py videos_personal/01-my-video --lang all --final
  python tools/render.py videos_personal/01-my-video --scene Intro  # just one scene

Outputs (all git-ignored):
  out/<slug>.<lang>[.draft].mp4   the video (voice muxed in if audio/voice.<lang>.* exists)
  out/<slug>.<lang>.cues.md        when to say each beat (for recording)
  out/<slug>.<lang>.srt            subtitles from the narration text

Voice: if you recorded with tools/present.py (audio/takes.<lang>.json), every beat is
rendered exactly as long as you spoke it and the voice track is rebuilt from your takes
(build/voice.<lang>.wav). Otherwise audio/voice.<lang>.* is muxed as is. --no-takes ignores takes.

Music: audio/music.<lang>.* or audio/music.* is mixed under the voice and comes up where there is
none (tools/music.py). --no-music leaves it out. --mux-only redoes voice and music on the scenes
already rendered, without running manim.

Layer: overlay.py in the video folder (brand/overlay.py), e.g. a character who reacts, is rendered
after the scenes and laid on top. --no-overlay leaves it out; --overlay-only redoes it and the sound.

If config.local.yaml sets `drive_renders: /mnt/g/...`, full renders are also copied
there (Google Drive for desktop syncs them to your phone). --no-drive skips it.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import yaml

import music as music_mod
import takes as takes_mod

ROOT = Path(__file__).resolve().parent.parent

QUALITY = {"l": ("-ql", "480p15"), "m": ("-qm", "720p30"),
           "h": ("-qh", "1080p60"), "k": ("-qk", "2160p60")}


def run(cmd, env=None, cwd=None):
    print("$", " ".join(map(str, cmd)), flush=True)
    r = subprocess.run(cmd, env=env, cwd=cwd)
    if r.returncode:
        sys.exit(f"command failed ({r.returncode})")


def seconds(f: Path) -> float:
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                 "csv=p=0", str(f)], capture_output=True, text=True, check=True).stdout)


def fmt_ts(t: float, srt=False) -> str:
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    if srt:
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"
    return f"{int(m):02d}:{s:05.2f}"


def render_lang(vdir: Path, meta: dict, lang: str, q: str, draft: bool, only: str | None,
                use_takes: bool = True, use_music: bool = True, mux_only: bool = False,
               use_overlay: bool = True, overlay_only: bool = False):
    flag, res = QUALITY[q]
    scenes = meta["scenes"]
    if only:
        scenes = [s for s in scenes if s == only] or sys.exit(f"scene {only} not in video.yaml")
    media = vdir / "build" / "media"
    env = {**os.environ, "VIDEO_LANG": lang, "TELEPROMPTER": "1" if draft else "0",
           "PYTHONPATH": str(vdir.parent.parent) + os.pathsep + os.environ.get("PYTHONPATH", "")}
    timings = takes_mod.write_timings(vdir, lang, vdir / "build" / f"timings.{lang}.json") \
        if use_takes else None
    if timings:
        env["BEAT_TIMINGS"] = str(timings)
        print(f"using your recorded takes ({takes_mod.takes_file(vdir, lang).name}) for beat timing")
    suffix = ".draft" if draft else ""
    parts = []
    for s in scenes:
        name = f"{s}.{lang}{suffix}"
        if not (mux_only or overlay_only):
            run(["manim", flag, "-v", "WARNING", "--progress_bar", "none", "--media_dir", str(media), "-o", name, "scenes.py", s],
                env=env, cwd=vdir)
        mp4 = media / "videos" / "scenes" / res / f"{name}.mp4"
        if not mp4.exists():
            sys.exit(f"expected output not found: {mp4}")
        parts.append(mp4)

    out = vdir / "out"
    out.mkdir(exist_ok=True)
    slug = meta.get("slug", vdir.name)
    tag = f"{only}." if only else ""
    final = out / f"{slug}.{tag}{lang}{suffix}.mp4"

    lst = vdir / "build" / f"concat.{lang}.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    silent = vdir / "build" / f"silent.{lang}{suffix}.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
         "-i", lst, "-c", "copy", silent])

    if use_overlay and (vdir / "overlay.py").exists():
        layer = media / "videos" / "overlay" / res / f"Overlay.{tag}{lang}.mov"
        if not mux_only or not layer.exists():
            run(["manim", flag, "-t", "-v", "WARNING", "--progress_bar", "none", "--media_dir", str(media), "-o",
                 layer.stem, "overlay.py", "Overlay"], env={**env, "OVERLAY_SCENES": ",".join(scenes)}, cwd=vdir)
        topped = silent.with_name(f"overlaid.{tag}{lang}{suffix}.mp4")
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", layer, "-filter_complex",
             "[0:v][1:v]overlay=format=auto:eof_action=pass", "-an", "-c:v", "libx264", "-crf", "16",
             "-preset", "slow", "-pix_fmt", "yuv420p", topped])
        silent = topped

    voice = next(iter(sorted((vdir / "audio").glob(f"voice.{lang}.*"))), None)
    if timings:
        voice = vdir / "build" / f"voice.{lang}{('.' + only) if only else ''}.wav"
        warns = takes_mod.assemble(vdir, scenes, lang, voice)
        if warns:
            print("\n[takes] " + "\n[takes] ".join(warns) + "\n")
    if use_music and voice and not only:             # one scene alone has no music
        track = next(iter(sorted((vdir / "audio").glob(f"music.{lang}.*"))
                          + sorted((vdir / "audio").glob("music.*"))), None)
        if track:
            lv = meta.get("music") or {}
            mixed = vdir / "build" / f"mix.{lang}.wav"
            free = music_mod.mix(voice, track, mixed, seconds(silent), lv.get("under", music_mod.UNDER),
                                 lv.get("alone", music_mod.ALONE))
            print(f"music from {track.name}, up at " + ", ".join(f"{a:.0f}-{b:.0f} s" for a, b in free))
            voice = mixed
    if voice and (timings or not only):
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", voice,
             "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
             final])
        print(f"voice muxed from {voice.name}")
    else:
        shutil.copy(silent, final)

    if not only:
        write_cues(vdir, meta, lang, out / f"{slug}.{lang}")
    print(f"\n==> {final}")
    return final


def check_studio(vdir: Path, meta: dict):
    """Warn if the video was made with another studio version (major.minor)."""
    have = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    have = ".".join(have.split(".")[:2])
    want = str(meta.get("studio") or "")
    if not want:
        print(f"[studio] {vdir.name}/video.yaml has no `studio:` version (this studio is {have})")
    elif want != have:
        print(f"[studio] {vdir.name} is made with studio {want}, this is {have}: it may render "
              f"differently. Exact old look: git -C {ROOT} worktree add /tmp/studio-{want} v{want}.0")


def drive_dir() -> Path | None:
    """Renders folder inside the locally synced Google Drive (config.local.yaml)."""
    cfg = ROOT / "config.local.yaml"
    if not cfg.exists():
        return None
    d = (yaml.safe_load(cfg.read_text(encoding="utf-8")) or {}).get("drive_renders")
    return Path(d).expanduser() if d else None


def publish(vdir: Path, files: list[Path]):
    base = drive_dir()
    if base is None:
        return
    if not base.exists():
        print(f"[drive] {base} not reachable (Drive for desktop running? /mnt/g mounted?) - skipped")
        return
    dst = base / vdir.name
    dst.mkdir(parents=True, exist_ok=True)
    for f in files:
        if f.exists():
            shutil.copy(f, dst / f.name)
            print(f"[drive] {dst / f.name}")


def write_cues(vdir: Path, meta: dict, lang: str, stem: Path):
    offset, rows = 0.0, []
    for s in meta["scenes"]:
        f = vdir / "build" / "cues" / f"{s}.{lang}.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        for c in d["cues"]:
            rows.append((offset + c["start"], c["duration"], s, c["id"], c["text"]))
        offset += d["duration"]
    md = [f"# Cue sheet ({lang}) - total {fmt_ts(offset)}\n",
          "| time | dur | scene | beat | narration |", "|---|---|---|---|---|"]
    srt = []
    for t, d, s, bid, txt in rows:
        clean = " ".join(str(txt).split())
        md.append(f"| {fmt_ts(t)} | {d:.1f}s | {s} | {bid} | {clean or '*(silent)*'} |")
        if clean:  # silent beats (no narration) get no subtitle
            srt.append(f"{len(srt) + 1}\n{fmt_ts(t, True)} --> {fmt_ts(t + d - 0.3, True)}\n{clean}\n")
    Path(f"{stem}.cues.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    Path(f"{stem}.srt").write_text("\n".join(srt), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video", type=Path)
    ap.add_argument("--lang", default="it", help="it | en | all")
    ap.add_argument("--final", action="store_true", help="1080p60, no teleprompter")
    ap.add_argument("-q", "--quality", choices=QUALITY, help="override quality")
    ap.add_argument("--scene", help="render only this scene")
    ap.add_argument("--no-takes", action="store_true",
                    help="ignore recorded takes (estimated timing, no rebuilt voice)")
    ap.add_argument("--no-music", action="store_true", help="leave the background music out")
    ap.add_argument("--mux-only", action="store_true",
                    help="keep the scenes already rendered, redo only voice and music")
    ap.add_argument("--no-overlay", action="store_true", help="leave the overlay.py layer out")
    ap.add_argument("--overlay-only", action="store_true",
                    help="keep the scenes already rendered, redo only the layer and the sound")
    ap.add_argument("--no-drive", action="store_true", help="don't copy to Google Drive")
    a = ap.parse_args()

    vdir = a.video.resolve()
    meta = yaml.safe_load((vdir / "video.yaml").read_text(encoding="utf-8"))
    check_studio(vdir, meta)
    langs = meta.get("languages", ["it", "en"]) if a.lang == "all" else [a.lang]
    q = a.quality or ("h" if a.final else "l")
    for lang in langs:
        final = render_lang(vdir, meta, lang, q, draft=not a.final, only=a.scene,
                            use_takes=not a.no_takes, use_music=not a.no_music,
                            mux_only=a.mux_only,
                            use_overlay=not a.no_overlay, overlay_only=a.overlay_only)
        if not a.no_drive and not a.scene:
            slug = meta.get("slug", vdir.name)
            publish(vdir, [final, vdir / "out" / f"{slug}.{lang}.cues.md",
                           vdir / "out" / f"{slug}.{lang}.srt"])


if __name__ == "__main__":
    main()
