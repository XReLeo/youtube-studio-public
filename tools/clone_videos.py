#!/usr/bin/env python
"""Clone every video repo into its folder, or pull it if present.

  <owner>/video-NN-slug       -> videos_personal/NN-slug
  <owner>/video-difa-NN-slug  -> videos_difa/NN-slug

  python tools/clone_videos.py                 # your own repos
  python tools/clone_videos.py --owner NAME    # another account or organization

Only the repos your GitHub account can see are cloned (ask the owner for access).
"""
import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# GitHub repo prefix -> folder, most specific first; keep in step with new_video.py
FOLDERS = [("video-difa-", "videos_difa"), ("video-", "videos_personal")]


def gh(*args) -> str:
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=True).stdout


def destination(name: str) -> Path:
    """Local folder of a video repo."""
    prefix, folder = next((p, f) for p, f in FOLDERS if name.startswith(p))
    return ROOT / folder / name.removeprefix(prefix)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", help="GitHub account or org (default: your gh account)")
    a = ap.parse_args()
    owner = a.owner or gh("api", "user", "-q", ".login").strip()
    # every repo this account can reach: own, shared as collaborator, or via an organization
    names = gh("api", "--paginate", "-q", ".[].full_name",
               "user/repos?affiliation=owner,collaborator,organization_member&per_page=100").split()
    found = sorted(n.split("/", 1)[1] for n in names
                   if n.lower().startswith(owner.lower() + "/video-"))
    if not found:
        print(f"no video-* repos of {owner} visible to you (ask {owner} for access, or use --owner)")
    for name in found:
        dst = destination(name)
        if (dst / ".git").exists():
            print(f"pull  {dst.relative_to(ROOT)}")
            subprocess.run(["git", "-C", str(dst), "pull", "--ff-only", "-q"])
        else:
            print(f"clone {dst.relative_to(ROOT)}")
            subprocess.run(["gh", "repo", "clone", f"{owner}/{name}", str(dst), "--", "-q"])


if __name__ == "__main__":
    main()
