---
name: anime-episode
description: Plan an anime episode's plot (cold open, A and B plots, structure, value shifts, ending hook) with the anime-generator repo, then break it into scene folders (a plan per scene, profiles for the cast and places) for the anime-scene skill. Drafts only.
---

# Anime episode generator

Episodes are about **plot structure**: one complete story that also moves the season. `$ROOT` is the repo root (`${CLAUDE_PLUGIN_ROOT}` when installed as a plugin).

## Steps
1. **Read** `$ROOT/fundamentals/story-episode.md` and `scene-engagement.md`. If the episode belongs to a season, read the season spec and its built `season.md`: this episode's A plot, B plot, focus, arc beats, plot points and setups come from there.
2. **Start the spec:** `python3 -I $ROOT/generator/animegen.py new episode <id> --dir <folder>` (set `season_file` to link the season).
3. **Interview** what the season doesn't already settle: the logline, the structure (three-act, kishōtenketsu for quiet and character episodes, action, or short), the target length, the cold open, the turn, the climax and the ending type (cliffhanger, revelation, sting, quiet hook, resolution).
4. **Write the beat sheet:** every part of the chosen structure, in order, each pointing at a scene.
5. **Plan the scenes:** the episode lists them in order (`scenes:` with each `id`); each scene's plan lives in its own folder beside the episode, `<scene id>/scene.yaml` (`scene_plan:`): a purpose, goal, conflict, turn, outcome, hook, a value shift that actually changes (and its direction, alternating up and down), a register (alternate action and quiet), place, characters, estimated seconds, and its story **moments** in order. No camera or beats here: those come later in the scene's shot list.
6. **Profiles:** every character and place the episode uses needs a profile in the project (`characters/<id>.yaml`, `places/<id>.yaml`; `animegen.py new character|place <id> --dir characters|places`): who they are, the reference images, and the lines the prompt prints (lock, moves_like, fighting_style; light and weather). Write new ones with the person; reuse existing ones.
7. **Lint until clean:** `animegen.py lint episode.yaml`.
8. **Build:** `animegen.py build episode.yaml --stubs` writes `out/episode.md` and, for every scene without a folder yet, the folder with its plan and an empty `shotlist.yaml`.
9. **Deliver** episode.md, then turn the scenes into shot lists one at a time with the anime-scene skill, starting with the hook scene or the one the person cares most about.
