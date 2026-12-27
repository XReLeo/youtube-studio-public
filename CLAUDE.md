# YouTube channel: physics, mathematics, philosophy

Italian-first channel, every video also produced in English. Videos are built
with **Manim Community** from the author's scripts. The author writes scripts
and records the voice; Claude builds the animations from scratch and iterates
on feedback.

## Layout

```
brand/            shared package: theme (palette, fonts), BeatScene, components, physics helpers,
                  overlay (transparent layer over a video)
  fonts/          bundled OFL fonts (CMU Serif, Inter, Merriweather, Source Sans Pro), installed by setup.sh
tools/
  render.py       render all scenes of a video, concat, cue sheet + .srt, mux voice if present
  present.py      slide-style presenter: author advances beats by key while the mic records
  readcheck.py    local speech recognition: flags takes not read as written (used by present.py)
  takes.py        recorded takes -> beat timings (BEAT_TIMINGS) + rebuilt voice track
  voice_align.py  one long recording from any app -> the same takes files (cleans it first)
  voice_clean.py  noise, harsh "s", clicks, tone, level, loudness of a voice recording
  music.py        compose an ambient track; render.py mixes any audio/music.* under the voice
  sheet.py        contact sheet (grid of frames) of a render, for visual review
  new_video.py    new video: folder from videos_personal/_template (--for difa: videos_difa/) + its own private GitHub repo
  clone_videos.py clone/pull every video repo into its folder (new machine)
videos_personal/  the author's channel
  _template/      starting point of every video, DIFA ones included
  NN-slug/        one folder per video, EACH ITS OWN GIT REPO (see below); ignored here
videos_difa/      videos for the DIFA department (Unibo), same structure
  CLAUDE.md       University rules: READ BEFORE ANY WORK on a DIFA video
.claude/skills/   make-video, visual-style, translate-en
```

## Repositories

- This folder is the **studio** repo (`youtube-studio-public`): brand, tools, skills, template.
  Other people use it too (see README.md): keep tools general, documented, and free of personal paths.
  Versioned with `pyproject.toml` `version` and git tags `vX.Y.Z`.
- Every video is its own private repo `<owner>/video-NN-slug`, cloned at `videos_personal/NN-slug`;
  DIFA videos are `<owner>/video-difa-NN-slug`, cloned at `videos_difa/NN-slug`.
  Its `video.yaml` has `studio: "X.Y"`, the studio version it is made with; render.py warns on
  a mismatch.
- A change that touches both is two commits: `git -C videos_personal/NN-slug ...` for the video, the
  studio root for the tools. Bump the studio minor version (and tag) when a change to `brand/`
  or the tools would make older videos render differently.

Per video:
```
video.yaml          slug, titles, ordered scene list, status, words/sec
script.it.md        the author's script: SOURCE OF TRUTH, edit only when asked
narration.it.yaml   script split into beats (id + text); what gets recorded
narration.en.yaml   English adaptation, same ids
strings.yaml        on-screen text per language, used via self.t("key")
scenes.py           one BeatScene subclass per section
overlay.py          optional: class Overlay(OverlayScene), laid over the whole video
assets/             images/svg used by the scenes
audio/              takes.<lang>.json + takes/<lang>/*.wav from present.py, or voice.<lang>.wav (git-ignored)
build/ out/         renders, cue sheets, contact sheets (git-ignored)
```

## Environment

Always run through the conda env: `conda run -n yt python tools/...` (or `conda activate yt`).
First-time setup on a new machine: `./setup.sh`.

## Commands

```bash
conda run -n yt python tools/render.py videos_personal/NN-slug                 # draft: 480p15, IT, teleprompter
conda run -n yt python tools/render.py videos_personal/NN-slug --scene Intro   # one scene only
conda run -n yt python tools/render.py videos_personal/NN-slug --lang en
conda run -n yt python tools/render.py videos_personal/NN-slug --final --lang all   # 1080p60 IT+EN
conda run -n yt python tools/present.py videos_personal/NN-slug [--resume|--scene X|--from id|--review]   # record
conda run -n yt python tools/sheet.py videos_personal/NN-slug/out/<file>.mp4 --every 2.5
```

## Production workflow (B: animate first, record after)

1. Author drops a script into `script.it.md`.
2. Claude splits it into beats (`narration.it.yaml`), writes `strings.yaml` and `scenes.py`.
3. Draft render, then **Claude reviews its own contact sheets** and fixes layout problems
   before showing anything.
4. Author watches the draft and asks for changes.
5. The author records with `tools/present.py` (draft on screen, advances each beat by key,
   mic records). `--final` then renders every beat exactly as long as it was spoken and muxes
   the voice rebuilt from the takes. (Recorded in another app in one go, best while the draft plays:
   `tools/voice_align.py VIDEO recording.wav`, check the lines marked "?", then render.) Under WSLg the mic runs ~3% fast: takes are stamped with
   the system clock and each session is resampled to a true 48 kHz; keep it that way.
6. English: adapt `narration.en.yaml` + `strings.yaml` (skill translate-en), render `--lang en`,
   the author records `voice.en.wav`.

Use the `make-video` skill for steps 2-3 and `visual-style` for every visual decision.

## Rules

- Scenes subclass `BeatScene` and `from brand import *`. Never hardcode colours, fonts, or
  on-screen text in scenes: colours from the palette, text from `strings.yaml`.
- Anything reusable across videos goes into `brand/`, not copied between videos.
- Never invent physics. If the script is ambiguous or wrong, ask the author. Numbers, formulas
  and units must be right in both languages.
- Do not edit `script.it.md` unless asked; suggestions go in chat.
- Never commit renders or audio. Commit only when the author asks; commit each change in the
  repo it belongs to (video repo vs studio).
