---
name: translate-en
description: Use when producing the English version of a video: adapting narration.it.yaml to narration.en.yaml and filling the en side of strings.yaml.
---

# Italian → English adaptation

The English version is an **adaptation for a native English-speaking audience**, read
aloud by the author (a non-native speaker), not a literal translation.

## Rules
- Same beat ids, same order, same meaning per beat (the animation is shared).
- Keep each beat about as long as the Italian, ideally a bit shorter (English is ~10–15% more compact).
  The renderer re-times beats from word count, but big differences change the pacing.
- Natural spoken English: short sentences, contractions where they sound natural, no Italian
  calques ("make a reasoning" → "think it through", "argument" ≠ "argomento" as topic).
- Easy for the author to pronounce: avoid tongue-twisters and long clusters of hard words
  when a simpler synonym exists. Flag in chat any word with tricky pronunciation (with IPA or a hint).
- Science terms: the standard English term (anidride carbonica → carbon dioxide; "legge di
  Stefan-Boltzmann" → "the Stefan–Boltzmann law"). Units unchanged (SI, °C), possibly adding °F
  only if the author asks.
- Quotes from philosophers: use an established English translation when it exists, and say which.
- Cultural references that won't land: propose an alternative in chat, don't silently change.
- `strings.yaml`: fill every `en:`; keep on-screen text short, title case for titles.
- Also give the English YouTube title + description proposal in chat when asked.

## Check
Render `--lang en` draft, make a contact sheet, check that longer English labels don't overflow
or overlap.
