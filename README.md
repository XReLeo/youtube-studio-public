# youtube-studio

Tools for making explainer videos (physics, mathematics, philosophy) with
[Manim Community](https://www.manim.community/): a shared visual style, scenes paced by the
narration script, a slide-style recorder for the voice, and one-command renders in
Italian and English.

This repo is the **studio**: everything shared between videos. Each video lives in a
repo of its own and is cloned into `videos_personal/` (the channel) or
`videos_difa/` (videos for the DIFA department, which follow the University rules in
`videos_difa/CLAUDE.md`).

**New here, or making a video about your research at DIFA? Start from the step-by-step guide: [docs/GUIDE.md](docs/GUIDE.md).**

- [How it works](#how-it-works)
- [1. What you need](#1-what-you-need)
- [2. Install](#2-install)
- [3. Try it, and get your videos](#3-try-it-and-get-your-videos)
- [4. Make a video](#4-make-a-video)
- [5. Record the voice](#5-record-the-voice)
- [6. Final render and English version](#6-final-render-and-english-version)
- [Working together](#working-together)
- [Using the studio for your own channel](#using-the-studio-for-your-own-channel)
- [Command reference](#command-reference)
- [Troubleshooting](#troubleshooting)

## How it works

```
youtube-studio/            this repo
  brand/                   the look: palette, fonts, BeatScene, components, molecules, physics helpers
  tools/                   render, present (record), sheet (review), new_video, clone_videos
  .claude/skills/          instructions for Claude Code: make-video, visual-style, translate-en
  videos_personal/_template/  starting point of every video
  videos_personal/NN-slug/    one video = one git repo (<owner>/video-NN-slug), ignored by the studio
  videos_difa/NN-slug/        same, for DIFA videos (<owner>/video-difa-NN-slug)
```

A video is a narration script split into **beats** (one sentence, one visual change).
Scenes animate inside `with self.beat("id"):` blocks, so the picture always waits for the
words. You render a draft with the text on screen, record the voice by advancing the beats
like slides, and the final render lasts exactly as long as you spoke.

Each video's `video.yaml` names the studio version it was made with (`studio: "0.1"`).
Studio versions are git tags (`v0.1.0`, ...), so an old video can always be re-rendered as it was.

## 1. What you need

The studio is public: anyone can clone it. A GitHub account is needed only to keep your videos on
GitHub, as private repos in your own account; `new_video.py --no-github` works without one.
Claude Code (paid) writes the animations from your script; you can also write the scenes by hand.
To work on someone else's video, ask them to invite you to its repo.

## 2. Install

Supported: **Linux**, and **Windows through WSL2** (Ubuntu). macOS renders fine, and
`present.py` records there through Core Audio (new: tell us if something doesn't work).

Prerequisites, once per machine:

| What | How (Ubuntu / WSL2) |
|---|---|
| git | `sudo apt install git` |
| conda | [Miniforge](https://conda-forge.org/download/), then reopen the terminal |
| LaTeX | `sudo apt install texlive texlive-latex-extra texlive-fonts-recommended dvisvgm` |
| GitHub CLI | [cli.github.com](https://cli.github.com) (or `sudo apt install gh`), then `gh auth login -h github.com -p https -w` |

Then:

```bash
git clone https://github.com/XReLeo/youtube-studio-public.git ~/youtube-studio
cd ~/youtube-studio
./setup.sh             # checks the prerequisites, installs fonts and the conda env "yt"
conda activate yt      # every command below runs inside this env
```

`setup.sh` is safe to re-run: do it after pulling a new studio version, it updates the env.
ffmpeg, Manim and every Python dependency come with the conda env; nothing else to install.

## 3. Try it, and get your videos

```bash
python tools/clone_videos.py      # on a new machine: clones (or updates) your video repos
```

Videos land in `videos_personal/NN-slug/` or `videos_difa/NN-slug/` (`--owner NAME` for another account). No videos yet? Check that everything works with an empty one:

```bash
python tools/new_video.py "my video" --no-github
python tools/render.py videos_personal/01-my-video --scene Intro
# -> videos_personal/01-my-video/out/my-video.Intro.it.draft.mp4
```

## 4. Make a video

```bash
python tools/new_video.py "black holes" --title "I buchi neri" --topic fisica
```

creates `videos_personal/NN-black-holes/` from the template, with its own git repo and a private
GitHub repo `video-NN-black-holes` in your account (`--for difa` for a DIFA video, `--owner ORG` for an organization,
`--no-github` for local only). Inside a video:

| File | What it is |
|---|---|
| `script.it.md` | the author's script: the source of truth |
| `narration.it.yaml` | the script split into beats (`id` + `text`): what gets recorded |
| `narration.en.yaml` | English adaptation, same ids |
| `strings.yaml` | on-screen text in both languages, used as `self.t("key")` |
| `scenes.py` | one `BeatScene` subclass per section, listed in order in `video.yaml` |
| `video.yaml` | titles, scene order, studio version, reading speed (`wps`), pauses |
| `assets/` | images and data used by the scenes (with `CREDITS.md`) |
| `audio/` | your recordings (git-ignored: back them up yourself) |

The usual way: write the script, then open Claude Code in the studio folder and ask it to build
the video. The skills in `.claude/skills/` tell it how (beats, scenes, style, self-review).
`CLAUDE.md` holds the rules it follows. You can also write scenes by hand:

```python
from brand import *

class Intro(BeatScene):
    def construct(self):
        with self.beat("intro-1"):
            self.play(Write(title(self.t("title"))))
```

Iterate with drafts (480p, narration shown at the bottom as a teleprompter):

```bash
python tools/render.py videos_personal/NN-slug                 # whole video
python tools/render.py videos_personal/NN-slug --scene Intro   # one scene, much faster
python tools/sheet.py videos_personal/NN-slug/out/<file>.mp4   # contact sheet to review the frames
```

Outputs go to `videos_personal/NN-slug/out/`: the video, `*.cues.md` (when each beat starts) and
`*.srt` subtitles.

## 5. Record the voice

Record with the draft on screen, advancing the beats yourself like slides:

```bash
python tools/render.py videos_personal/NN-slug        # the draft you will present
python tools/present.py videos_personal/NN-slug
```

Each beat plays its animation, then holds on its last frame until you move on. The
microphone records the whole time. Under the picture: what to say now, what comes next, an
amber bar while the animation is still running, and a mic level meter.

| Key | Action |
|---|---|
| Space, →, PageDown, Enter, click | next beat (saves this one) |
| ←, PageUp | redo the previous beat |
| R | redo the current beat |
| M | mark the beat (e.g. its text needs fixing); marks are listed at the end |
| P | pause (the current beat restarts when you resume) |
| F | fullscreen |
| Esc | quit (beats already passed are saved) |

A presentation clicker works (it sends PageDown/PageUp). Beats without narration advance by
themselves. You don't need to do it in one go:

```bash
python tools/present.py videos_personal/NN-slug --resume          # first beat not recorded yet
python tools/present.py videos_personal/NN-slug --scene Storia    # one scene
python tools/present.py videos_personal/NN-slug --from sto-12     # re-record from a beat on
```

**Reading check.** After each take, the studio transcribes it on your computer (Whisper, nothing
is uploaded) and compares it with the beat's text. If a word is missing, changed or repeated, a
red strip names the beat and the words a few seconds later: press ← to redo it, or carry on.
At the end it lists the flagged takes; redo just those with:

```bash
python tools/present.py videos_personal/NN-slug --review
```

Numbers and short words (articles, "di", "e") are not checked: recognition writes them in too
many ways. The model (about 480 MB) downloads on first use. `--no-check` turns it off.

**Microphone.** `present.py` records from the system's default input. To use another one:

```bash
python tools/present.py videos_personal/NN-slug --list-mics       # see them
python tools/present.py videos_personal/NN-slug --mic "MV7"       # number or part of the name
```

It watches the microphone while you record: if the audio stops or arrives too slowly, it drops
the takes that may be affected, starts a new recording and asks you to redo from there.

Takes are saved in `audio/takes.<lang>.json` and `audio/takes/<lang>/*.wav`; a new take of
a beat replaces the old one. Tips: use headphones, wait for the amber bar to end before
moving on (or the animation will finish over silence), and leave a breath before each
key press.

Alternative: record in any audio app, in one go, reading the script while the draft plays.
Then let the studio clean the recording and match it to the beats:

```bash
python tools/voice_align.py videos_personal/NN-slug recording.wav --dry-run   # look at the match first
python tools/voice_align.py videos_personal/NN-slug recording.wav             # clean it and save the takes
```

Lines marked `?` need a check (a wrong match, or words that are not in the script);
`--set <beat>=<seconds>` fixes one. To clean any other recording: `python tools/voice_clean.py IN.wav OUT.wav`.

## 6. Final render and English version

```bash
python tools/render.py videos_personal/NN-slug --final            # 1080p60, your voice muxed in
python tools/render.py videos_personal/NN-slug --final --lang en
python tools/render.py videos_personal/NN-slug --final --lang all
```

**Layer on top** (optional): a class `Overlay` in the video's `overlay.py` is rendered with a transparent
background and laid over the finished scenes, for example a character who reacts to what you say. See
`brand/overlay.py`. `--overlay-only` redoes just the layer, `--no-overlay` leaves it out.

**Music**: `python tools/music.py videos_personal/NN-slug` composes a calm track, or put any track you have
the rights to in `audio/music.<ext>`. `render.py` keeps it low under your voice and brings it up where
the voice stops for 3 s or more. `--mux-only` redoes the sound without rendering the scenes again
(same quality flags as the render); `--no-music` leaves it out. Levels: `music: {under: -33, alone: -18}`
in `video.yaml`.

With takes, every beat lasts exactly as long as you spoke it and the voice track is rebuilt
from your takes; the log lists beats not recorded yet. `--no-takes` ignores them.

For English, adapt `narration.en.yaml` and the `en` side of `strings.yaml` (Claude Code:
skill `translate-en`), then render and record with `--lang en`.

Optional: copy `config.local.example.yaml` to `config.local.yaml` to have full renders also
copied to a synced folder (Google Drive, Dropbox) to watch them on the phone.

## Working together

- **Two kinds of repo.** Changes to a video are committed in that video's repo
  (`git -C videos_personal/NN-slug ...`); changes to tools or style in the studio. One change that
  touches both is two commits.
- **Never commit renders or audio.** `build/`, `out/` and `audio/` are git-ignored; back up
  recordings elsewhere.
- **Studio changes go through a branch and a pull request**, see [CONTRIBUTING.md](CONTRIBUTING.md).
  A change that makes older videos render differently bumps the version.
- **Stay up to date:** `git pull` in the studio, then `./setup.sh`; `python tools/clone_videos.py`
  pulls every video.
- Physics, numbers and units must be right in both languages; when in doubt, ask the author.

## Using the studio for your own channel

The studio currently carries one channel's identity. To start your own channel with it:

1. Fork this repo to your account.
2. Change the look in `brand/theme.py` (palette, fonts, sizes); put font files in
   `brand/fonts/` (keep their licences).
3. Rewrite the top of `CLAUDE.md` (channel, languages, workflow) and review the skills in
   `.claude/skills/`, especially `visual-style`.
4. Create videos with `new_video.py` in your own account.

Making the brand switchable without a fork (a per-channel config) is planned, not done yet.

## Command reference

| Command | Does |
|---|---|
| `./setup.sh` | check prerequisites, install fonts, create/update the `yt` env |
| `tools/clone_videos.py [--owner X]` | clone or update every video repo you can access |
| `tools/new_video.py NAME [--title T] [--topic T] [--for personal\|difa] [--owner X] [--no-github]` | new video + repo |
| `tools/render.py VIDEO [--scene S] [--lang it\|en\|all] [--final] [-q l\|m\|h\|k] [--no-takes] [--no-drive]` | render |
| `tools/present.py VIDEO [--lang L] [--scene S] [--from ID] [--resume] [--review] [--hq] [--mic M] [--list-mics] [--audio auto\|device\|pulse] [--no-check]` | record the voice |
| `tools/readcheck.py TEXT TAKE.wav [--lang L]` | check one recording against its text |
| `tools/voice_align.py VIDEO RECORDING [--lang L] [--dry-run] [--set BEAT=S] [--max-pause S] [--raw]` | match one long recording to the beats, cleaning it first |
| `tools/voice_clean.py IN OUT [--tone T] [--noise-db D] [--pause-db D] [--lufs L]` | clean a voice recording |
| `tools/music.py VIDEO [--lang L] [--seed N]` | compose calm background music that follows the voice |
| `tools/sheet.py MP4 [--every SEC] [--cols N]` | contact sheet for review |

Run any of them with `--help` for details.

## Troubleshooting

- **`conda: command not found`** after installing Miniforge: open a new terminal.
- **LaTeX errors when rendering formulas**: install the LaTeX packages listed in Install.
- **Text in the wrong font**: re-run `./setup.sh`, then log out and in (font cache).
- **`present.py`: no audio from the microphone**: on WSL2 the Windows microphone reaches
  Linux through WSLg, which uses Windows' *default* input device; check Windows *Settings →
  Privacy → Microphone* allows desktop apps, then run `wsl --shutdown` in PowerShell and reopen.
  Elsewhere, see `--list-mics` and pick one with `--mic`.
- **`present.py`: "Microphone problem (audio arriving at 73% of its speed)"**: typical of a
  Bluetooth microphone through WSLg. Use a USB or built-in microphone, or record in a Windows
  app and use `voice_align.py`. Bluetooth microphones also record at phone quality.
- **`present.py`: "clip doesn't match the last cue file"**: re-render the draft of that
  scene, as the message says.
- **`[studio] ... is made with studio X, this is Y`**: the video was made with another
  studio version; it may look different. The message shows how to render with the old one.
- **`gh` asks for login / clone fails**: `gh auth login -h github.com -p https -w`, and check
  for someone else's video, that you accepted the invitation to its repo.

## Licence

The code, docs and template are under the [MIT licence](LICENSE): use and change them freely, keeping the
copyright notice. The fonts in `brand/fonts/` keep their own licences (see the `OFL-*.txt` files there).
The University of Bologna's name and logo aren't covered: `videos_difa/CLAUDE.md` links the rules for them.
This isn't an official University project.
