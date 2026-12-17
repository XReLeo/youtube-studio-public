# Contributing to the studio

Thanks for helping. This covers changes to the **studio** (brand, tools, skills, template).
Work on a single video happens in that video's repo; ask its owner how they want it.

## Workflow

1. Fork the repo (`gh repo fork --clone XReLeo/youtube-studio-public`), then make a branch: `git switch -c fix/present-mic-list`.
2. Make the change. Keep it general: no personal paths, accounts or machine-specific settings
   (those go in `config.local.yaml`, which is git-ignored).
3. Check it on a real video, at least one draft scene:
   `python tools/render.py videos_personal/01-my-video --scene Intro`.
4. Update the docs it touches: `README.md`, the `--help`/docstring of the tool, `CLAUDE.md`
   if it changes how Claude Code should work.
5. Push and open a pull request: `git push -u origin HEAD && gh pr create`.
   The owner reviews and merges.

## Versions

The studio version is `version` in `pyproject.toml`, tagged on `main` as `vX.Y.Z`.
Videos pin `studio: "X.Y"` in their `video.yaml`.

- **Patch** (0.1.0 → 0.1.1): fixes and additions that leave existing videos looking the same.
- **Minor** (0.1 → 0.2): anything that changes how an existing video renders (palette, fonts,
  components, timing rules). Say so in the pull request; after merging, the owner tags it
  and updates the videos that should move to the new look.

## Style

- Python 3.12, standard library + what `environment.yml` already has; ask before adding a
  dependency, and add it to `environment.yml`.
- Colours, fonts and sizes only from `brand/theme.py`; on-screen text only from `strings.yaml`.
- Tools print plain, actionable messages: what went wrong and the command that fixes it.
