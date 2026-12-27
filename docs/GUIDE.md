# Make a video about your research

A guide for PhD students of the department (DIFA, Università di Bologna), from an empty folder to a finished video.

You write the script and record your voice. Claude Code writes the animations as code, and you correct them by
telling it what to change. The studio tools match the pictures to your voice, clean the recording and add music.
You don't need to know how to edit video. You do need to be comfortable typing commands in a terminal.

## 1. Before you start

**Choose one idea.** Finish this sentence: "After the video, people will understand that …". Everything that doesn't
serve it stays out.

**Talk to your supervisor and group.** Agree on what can be shown, and on who checks the physics. Ask before using
anyone's photo, face, figure or logo.

**Know what you can't give to Claude.** What you type, and the files it opens, are sent to an outside company.
The University's policy says never to give a generative AI tool:

- unpublished results, yours or others', without adequate confidentiality guarantees
- anything confidential or under an NDA
- other people's personal data without consent or another legal basis

The simplest way to respect this is to make the video about work that is already published.

**Decide what kind of video it is.** Presenting your own research falls under the University's teaching and research
AI policy. A video that speaks for the department or the University falls under the stricter administrative one.
If you aren't sure, ask the department. The rules are collected in [`videos_difa/CLAUDE.md`](../videos_difa/CLAUDE.md).

**Get these ready:**

- a computer with Linux, macOS, or Windows with WSL2
- a GitHub account, to keep your video in a private repository of your own
- Claude Code, which needs a paid Claude subscription or a Claude Console account ([what you need](https://code.claude.com/docs/en/quickstart))
- a microphone and a quiet room
- the DIFA version of the University logo. It isn't public: ask grafica.comunicazione@unibo.it

## 2. Install, once

On Windows, first open PowerShell as administrator, run `wsl --install`, restart, and open **Ubuntu** from the Start menu.
Everything below is typed there.

```bash
sudo apt update
sudo apt install git gh curl texlive texlive-latex-extra texlive-fonts-recommended dvisvgm
```

Install [Miniforge](https://conda-forge.org/download/) (it provides `conda`) and Claude Code:

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

Close the terminal, open a new one, then tell git who you are, log in to GitHub and get the studio:

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
gh auth login -h github.com -p https -w
git clone https://github.com/XReLeo/youtube-studio-public.git ~/youtube-studio
cd ~/youtube-studio
./setup.sh
conda activate yt
```

`setup.sh` says what is missing, if anything; you can run it again safely.

**Each time you come back:** `cd ~/youtube-studio && conda activate yt`. All the commands in this guide run from there.

## 3. Create your video

```bash
python tools/new_video.py "dark matter" --title "Che cos'è la materia oscura" --for difa
```

This makes the folder `videos_difa/01-dark-matter` (the number depends on what you already have), with the
University's fonts and green, and a private GitHub repository for it in your own account. Below, `VIDEO` stands for your folder:

```bash
VIDEO=videos_difa/01-dark-matter          # again in every new terminal
python tools/render.py $VIDEO
```

The second command is a test. It should end with the path of a short video showing a title. If it does, everything works.

To watch a video from WSL, run `explorer.exe .` inside its `out/` folder: it opens in Windows.

## 4. Write the script

Write it in `script.it.md`, in your own words, as you would say it. This file is the source of truth: Claude
follows it and doesn't change it unless you ask.

```markdown
## Il trucco
Un'ambulanza che si avvicina ha un suono più acuto. Quando si allontana, più grave.
[VISUAL: ambulance with sound waves, closer together in front]
```

- `## Title` starts a new section, which becomes one scene.
- `[VISUAL: …]` says what you imagine on screen. It's optional.
- About 110 words make a minute, pauses included. Short sentences are easier to say and to animate.
- One new idea at a time, with something familiar to hold on to. For a wide audience, avoid equations.
- Read it aloud with a timer before going on. Changing a sentence now is cheap; after recording it isn't.

If you have only notes, ask Claude for a first version, then rewrite it until it sounds like you:

> Read my notes in videos_difa/01-dark-matter/script.it.md. Propose a 4-minute script for a wide audience.
> List every number and claim I should check, with a source. Don't animate anything yet.

## 5. Turn it into animations

Start Claude Code in the studio folder with `claude`. It reads the studio's rules by itself. Then ask:

> Make the first draft of videos_difa/01-dark-matter from its script. It's a DIFA video for a wide audience.
> Follow videos_difa/CLAUDE.md: logo card at the start and end, AI note, credits. The logo is in assets/.
> Ask me about anything unclear in the physics before you animate it.

Put the logo and your pictures in the video's `assets/` folder first.

Claude splits the script into **beats**. A beat is one sentence with one change on screen, and it's what keeps the picture
and the voice together. It writes the scenes, renders a draft and checks the frames for overlaps.

Watch the draft and say what to change, with the time or the sentence. Be concrete:

| Instead of | Say |
|---|---|
| "Make it nicer" | "At 1:20 the labels are too small to read on a phone" |
| "The trap is wrong" | "The six beams must cross at the centre, and be brighter there" |
| "Too fast" | "Hold the picture for two seconds after 'effetto Doppler'" |

Collect several corrections and send them together. Ask for one scene at a time while you work on it, because it's much faster:

```bash
python tools/render.py $VIDEO --scene Intro        # one scene
python tools/render.py $VIDEO                      # the whole draft
```

**Check the physics yourself.** Claude can be wrong and sound sure. Check every number, unit, formula, arrow
and label against a source, and write the sources in `references.md`. You answer for the result, not the tool.

## 6. Record your voice

Record when you're happy with the draft. There are two ways, and both start from a fresh draft (`python tools/render.py $VIDEO`).

**With the studio, sentence by sentence.** The draft plays like slides, you press Space to go on, and the microphone records:

```bash
python tools/present.py $VIDEO
python tools/present.py $VIDEO --resume            # continue another day
```

`R` repeats the current sentence, `←` goes back to the previous one, `M` marks a sentence whose text
you want changed, `Esc` saves and quits. After each sentence the studio checks, on your computer, that
you read it as written; if not, a red strip tells you which words. Redo the flagged ones at the end with
`python tools/present.py $VIDEO --review`. Use a USB or built-in microphone: Bluetooth ones sound like
a phone call and often fail under WSL.

**With your own app, in one go.** Read the script in order while the draft plays, leaving a short pause between sentences.
Then let the studio clean the recording and match it to the beats:

```bash
python tools/voice_align.py $VIDEO recording.wav --dry-run     # look at the match first
python tools/voice_align.py $VIDEO recording.wav               # save it
```

It matches by pauses and lengths and doesn't recognise words. Check the lines marked `?`, and read exactly what is in the script.
From WSL, a file on the Windows desktop is usually at `/mnt/c/Users/<name>/Desktop/recording.wav`.

For a better sound, use headphones, keep the microphone close, and choose a room with curtains or carpets. Record one minute and listen before doing it all.

## 7. Put it together

Render with your voice. Every scene now lasts exactly as long as you spoke:

```bash
python tools/render.py $VIDEO --final -q m         # 720p, to check
```

Add music (optional). The studio composes a calm track, keeps it low under your voice and raises it where you don't speak:

```bash
python tools/music.py $VIDEO                       # --seed 4 for another variation
python tools/render.py $VIDEO --final -q m --mux-only
```

You can use another track instead, if you have the rights to it: save it as `audio/music.mp3`.

A character or labels on top of the whole video are possible too: ask Claude for an `overlay.py`.
Don't depict real people, even as cartoons, unless the department agrees.

When everything is right, make the full-quality version:

```bash
python tools/render.py $VIDEO --final              # 1080p, 60 frames per second
```

The video and its subtitles (`.srt`) are in `out/`. The subtitles use the words of the script, so correct them if you said something different.

**English version.** Ask Claude to "make the English version of VIDEO", check the translation, then record and render
with `--lang en`. The animations are the same.

## 8. Before you publish

Show the final version to someone in your group and to someone who isn't a physicist. Then check:

- [ ] Physics, numbers and translation checked by you, and by your supervisor
- [ ] Nothing unpublished or confidential in the video
- [ ] DIFA logo from the official file, on white, unchanged, at the start or the end
- [ ] Full names: Dipartimento di Fisica e Astronomia "Augusto Righi", Alma Mater Studiorum - Università di Bologna
- [ ] Permission for every photo, figure, sound and recognisable person
- [ ] Funding acknowledged, if your project requires it
- [ ] Use of AI declared at the start, in the credits and in the video description: tool, version, period, what for
- [ ] The University's rules for publishing videos read and followed

**The last point is still open.** Those rules are on the [intranet](https://intranet.unibo.it/ateneo/Pagine/ProduzionePubblicazioneVideoStreaming.aspx)
(Unibo login), and they aren't in the studio yet. Read them, and ask the department where the video should be published.

## 9. Save your work

Git keeps the script and the code, **not your voice, the music or the videos**. Copy the video's `audio/` and `out/` folders
to a disk or cloud folder of your own. The rest goes to GitHub:

```bash
git -C $VIDEO add -A
git -C $VIDEO commit -m "Second draft"
git -C $VIDEO push
```

If you improve a tool or draw something others could reuse, propose it to the studio: see [CONTRIBUTING.md](../CONTRIBUTING.md).

## If something goes wrong

- **`conda: command not found`**: close the terminal and open a new one.
- **`No module named manim`** (or `brand`): run `conda activate yt`.
- **GitHub refuses to create or push your video**: run `gh auth login -h github.com -p https -w` again.
- **No sound from the microphone in WSL**: in Windows, *Settings → Privacy → Microphone*, allow desktop apps. Then `wsl --shutdown` in PowerShell, and reopen.
- **The animation ends after your voice, or the reverse**: ask Claude to shorten or split that beat, or record it again with `present.py --from <beat>`.
- **Anything else**: paste the error to Claude Code in the studio folder. The [README](../README.md) has every command and option.
