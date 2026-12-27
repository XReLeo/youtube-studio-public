#!/usr/bin/env bash
# One-time setup (safe to re-run: it also updates the environment).
# Needs: conda (Miniconda/Miniforge) and LaTeX. See README.md -> Install.
set -uo pipefail
cd "$(dirname "$0")"

ok()   { printf '  \033[32mok\033[0m    %s\n' "$1"; }
warn() { printf '  \033[33mwarn\033[0m  %s\n' "$1"; }
fail() { printf '  \033[31mmissing\033[0m %s\n' "$1"; MISSING=1; }
MISSING=0

echo "1/4 Checking prerequisites"
if command -v conda >/dev/null; then ok "conda"; else
  fail "conda: install Miniforge from https://conda-forge.org/download/ and reopen the terminal"; fi
if command -v latex >/dev/null && command -v dvisvgm >/dev/null; then ok "LaTeX + dvisvgm"; else
  case "$(uname -s)" in
    Darwin) fail "LaTeX: brew install --cask mactex-no-gui   (or BasicTeX + tlmgr install standalone preview doublestroke)";;
    *)      fail "LaTeX: sudo apt install texlive texlive-latex-extra texlive-fonts-recommended dvisvgm";;
  esac
fi
if command -v gh >/dev/null; then
  if gh auth status >/dev/null 2>&1; then ok "GitHub CLI (logged in)"; else
    warn "GitHub CLI not logged in: run  gh auth login -h github.com -p https -w"; fi
else
  warn "GitHub CLI (gh) not found: needed to clone/create video repos. https://cli.github.com"
fi
[ "$MISSING" = 0 ] || { echo; echo "Install what is missing above, then run ./setup.sh again."; exit 1; }

echo "2/4 Fonts"
case "$(uname -s)" in
  Darwin) FONT_DIR="$HOME/Library/Fonts" ;;
  *)      FONT_DIR="$HOME/.local/share/fonts/yt-brand" ;;
esac
mkdir -p "$FONT_DIR"
cp brand/fonts/*.ttf brand/fonts/*.otf "$FONT_DIR/"
command -v fc-cache >/dev/null && fc-cache -f >/dev/null
if command -v fc-list >/dev/null && ! fc-list | grep -qi "CMU Serif"; then
  warn "CMU Serif not visible to the system yet (log out and in, then re-run)"
else ok "fonts installed in $FONT_DIR"; fi

echo "3/4 Python environment 'yt'"
if conda env list | grep -q '^yt '; then
  conda env update -q -n yt -f environment.yml >/dev/null && ok "environment updated"
else
  conda env create -q -f environment.yml && ok "environment created"
fi
conda run -n yt pip install -q -e . >/dev/null 2>&1 && ok "studio package (brand) installed"

echo "4/4 Smoke test"
if conda run -n yt python -c "import manim, pygame, yaml, sounddevice, brand" >/dev/null 2>&1; then
  ok "manim $(conda run -n yt manim --version 2>/dev/null | grep -o '[0-9][0-9.]*' | head -1), pygame, brand import fine"
else
  fail "python imports failed: run  conda run -n yt python -c 'import brand'  to see why"
  exit 1
fi

echo
echo "Done. Next:"
echo "  conda activate yt"
echo "  python tools/clone_videos.py     # get the video repos you have access to"
echo "  python tools/render.py videos_personal/<NN-slug> --scene Intro"
