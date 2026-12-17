---
name: make-video
description: Use when the author gives a video script (or changes to one) and wants it turned into Manim scenes; covers beat splitting, scene writing, draft render and self-review with contact sheets.
---

# From script to rendered draft

## 1. Read and understand
- Read `script.it.md` whole. Understand the argument before thinking about visuals:
  what is the ONE idea of each section, what must the viewer see to get it?
- Check the science. Ambiguities or errors: ask the author before animating.
- Read `brand/` (components, physics, theme) so you reuse what exists.

## 2. Split into beats (`narration.it.yaml`)
- One beat = one sentence or short idea = **one visual change**. 1–3 lines, ~3–10 s.
- ids: `<section>-<n>` (e.g. `bil-3`). Keep the author's wording exactly; only split it.
  If a sentence needs rewording for the voice, propose it in chat.
- Use `duration:` only for silent beats or deliberate pauses.

## 3. Plan the visuals (before code)
For each section write a short storyboard in your head or in chat:
what is on screen at the start, what changes at each beat, what is on screen at the end.
**The end state of a scene is the start state of the next one**, so scenes chain without cuts
to black.

## 4. Write the code
- `scenes.py`: one `BeatScene` per section, listed in order in `video.yaml`.
- Wrap animations in `with self.beat("id"):`; the scene waits for the narration to finish.
  If the log says a beat overran, shorten the animations or split the beat.
- On-screen text only via `self.t("key")` with both `it` and `en` in `strings.yaml`.
- Follow the `visual-style` skill. Promote reusable pieces into `brand/`.

## 5. Render and SELF-REVIEW (mandatory before showing the author)
```bash
conda run -n yt python tools/render.py videos_personal/NN-slug [--scene X]
conda run -n yt python tools/sheet.py videos_personal/NN-slug/out/<slug>.it.draft.mp4 --every 2.5
```
Read every sheet PNG and check:
- nothing clipped at frame edges or behind the teleprompter area (bottom 1 unit)
- no overlaps between labels, or labels over important lines
- one focal point per moment; the amber accent is on what the narration is talking about
- no black gaps/pops between scenes; nothing left on screen that should have gone
- text readable at phone size; formulas correct
Fix and re-render until clean. For detail, render a single scene at `-q m`.

## 6. Hand over
Tell the author: path of the draft mp4, total length, what you interpreted creatively,
and any doubts. Keep it short. Then iterate on their feedback (re-render only the scenes touched).
