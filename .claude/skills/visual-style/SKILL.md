---
name: visual-style
description: Use for every visual decision in the channel's Manim videos: palette roles, typography, layout, motion and pacing. Read before writing or changing any scene.
---

# Channel visual style

The look: **calm, precise, warm**. Dark ink background, warm paper-white text, few
saturated accents. Think of a well-typeset book come alive, not a flashy explainer.
Reference points: 3Blue1Brown (clarity, motion that explains), Kurzgesagt
(colour discipline), Bauhaus posters (geometry, whitespace).

## Colour: roles, not decoration (`brand/theme.py`)
| role | colour | use |
|---|---|---|
| INK | warm white | text, neutral objects |
| MUTED | grey | labels, secondary info, things not being discussed |
| AMBER | focus | THE thing the narration is about right now; highlights, key term in formula |
| TEAL | system | the main object/quantity; "good/balanced" state |
| CORAL | contrast | heat, infrared, error, the opposing element |
| SKY | cool | cold, light, water; counterpart of CORAL |
| VIOLET | abstract | philosophy, hypotheticals, invisible agents (gases, fields, ideas) |

- Colours stay saturated: shading (`sphere`, `cylinder`) darkens toward BG but mixes little white, so hues survive.
- Max 2–3 accents on screen. A colour keeps its meaning for the whole video
  (if infrared is CORAL once, it is CORAL everywhere).
- Never pure white/black, never manim default colours (BLUE, YELLOW…).
- Never leave things half-transparent ("ghosts"): the author dislikes it. Exception the author asked for: in a set of items described one by one (e.g. normal modes), `recede(mob, 0.6)` dims the others toward BG while one is described, then `recede(mob, 0)` brings them all back at the end. Second exception: light beams may be see-through, so that they add up and glow where they cross. To bring something forward, hide the rest completely with `FadeIn(dim())` (opaque) or FadeOut it; de-emphasise with MUTED colour at full opacity.

## Typography
- **CMU Serif** (Computer Modern, the 3Blue1Brown look) for ALL text: titles (`title()`, `quote()`),
  labels (`label()`, `heading()`, `kicker()`), readouts and tick numbers. It matches the LaTeX formulas.
  Animate text with `enter()`/`FadeIn`; `Write` is fine for formulas.
- **LaTeX** for all maths: `eq("P", "=", r"\sigma", "T^4")`; split into parts to colour terms.
  `Write` is fine for formulas.
- Sizes from the scale (`SIZE_TITLE` … `SIZE_SMALL`); body text never below `SIZE_SMALL`.
- Few words on screen. The voice explains; the screen shows. Never put the narration on screen.

## Layout
- Frame is 14.2 × 8. Keep content inside `SAFE_W × SAFE_H`, ≥0.5 from the edges.
- One focal point at a time. Place the main object off-centre when there is a readout or
  formula beside it; centre it when alone.
- Labels sit next to what they name (`next_to`, buff 0.15–0.3), same colour as the object.
- Bottom ~1 unit is reserved: teleprompter in drafts, YouTube controls/subtitles in finals.
- Consistent layout per video: the same diagram (ground, sun, …) stays put across scenes.

## Motion
- Durations: `RUN_FAST` 0.9, `RUN` 1.4, `RUN_SLOW` 2.4 (calm pacing). Every beat holds still ≥ `hold:` s (video.yaml) after its last animation so text can be read. Smooth rate funcs; `linear` only for
  propagation (rays, flows).
- Entrances: `enter()` (fade + small rise). Exits: `leave()`/`FadeOut`. `LaggedStart` for
  groups (lag 0.1–0.2).
- Transform to show that something *becomes* something else (same object, new state);
  fade to show replacement.
- Every motion must mean something. No idle wobbling, no spinning for decoration.
- Leave a breath (the beat padding) after a key reveal. Don't fill every second.
- Scenes chain: end state of one = start state of the next. No cuts to black mid-video.

## Topic flavours
- **Physics**: diagrams of the real system (ground, sun, rays via `wave_ray`, `glow_body`),
  live readouts, then the equation emerging from the picture.
- **Mathematics**: build objects step by step, transform equations term by term
  (`TransformMatchingTex`), colour-code each term the same in picture and formula.
- **Philosophy**: more typography, `quote()` cards, VIOLET for concepts, simple geometric
  metaphors (circles, arrows, sets) rather than illustrations. More stillness and space.
