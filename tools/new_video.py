#!/usr/bin/env python
"""Create a new video: folder from the template, its own git repo, private GitHub repo.

  python tools/new_video.py "buchi neri" --title "I buchi neri" --topic fisica
  python tools/new_video.py "buchi neri" --for difa       # in videos_difa/ (default: personal)
  python tools/new_video.py "buchi neri" --no-github      # local repo only
  python tools/new_video.py "buchi neri" --owner MY-ORG   # repo in an organization

The video lives in videos_personal/NN-slug or videos_difa/NN-slug (ignored by the studio repo)
and on GitHub as <owner>/video-NN-slug or <owner>/video-difa-NN-slug. video.yaml records the studio version it is made with.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tomllib
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "videos_personal" / "_template"   # shared by every folder
# --for NAME -> (folder, GitHub repo prefix); keep in step with clone_videos.py
FOLDERS = {"personal": ("videos_personal", "video-"), "difa": ("videos_difa", "video-difa-")}


def studio_version() -> str:
    """major.minor of the studio (pyproject.toml)."""
    v = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    return ".".join(v.split(".")[:2])


def slugify(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def run(cmd, cwd):
    print("$", " ".join(cmd), flush=True)
    if subprocess.run(cmd, cwd=cwd).returncode:
        sys.exit(f"failed: {' '.join(cmd)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--title", help="Italian title (default: name)")
    ap.add_argument("--topic", default="fisica", choices=["fisica", "matematica", "filosofia"])
    ap.add_argument("--for", dest="kind", default="personal", choices=list(FOLDERS),
                    help="which folder the video belongs to (default: personal)")
    ap.add_argument("--owner", help="GitHub account/org for the repo (default: your gh account)")
    ap.add_argument("--no-github", action="store_true", help="don't create the GitHub repo")
    a = ap.parse_args()

    parent, prefix = FOLDERS[a.kind]
    videos = ROOT / parent
    nums = [int(p.name[:2]) for p in videos.glob("[0-9][0-9]-*")]
    num = max(nums, default=0) + 1
    slug = slugify(a.name)
    folder = f"{num:02d}-{slug}"
    dst = videos / folder
    shutil.copytree(TEMPLATE, dst)
    for name in ("video.yaml", "README.md"):
        f = dst / name
        f.write_text(f.read_text(encoding="utf-8")
                     .replace("SLUG", slug).replace("TITLE_IT", a.title or a.name)
                     .replace("TOPIC", a.topic).replace("STUDIO", studio_version())
                     .replace("FOLDER", f"{parent}/{folder}"), encoding="utf-8")
    if a.kind == "difa":    # University fonts and colour (brand/theme.py)
        f = dst / "video.yaml"
        f.write_text(f.read_text(encoding="utf-8").replace("\ntitle:", "\nidentity: unibo-difa\ntitle:", 1), encoding="utf-8")

    run(["git", "init", "-q", "-b", "main"], dst)
    run(["git", "add", "-A"], dst)
    run(["git", "commit", "-q", "-m", f"New video: {a.title or a.name}"], dst)
    if not a.no_github:
        repo = f"{a.owner}/{prefix}{folder}" if a.owner else f"{prefix}{folder}"
        run(["gh", "repo", "create", repo, "--private", "--source", ".",
             "--remote", "origin", "--push"], dst)
    print(dst)


if __name__ == "__main__":
    main()
