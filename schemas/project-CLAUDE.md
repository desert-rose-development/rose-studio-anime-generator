# PROJECT_NAME: an anime project for anime-generator

This repo holds the story and assets: seasons, episodes, scenes, character and place art, and the tuning learned from real generations. The tools live in the separate anime-generator repo (path in `anime-project.yaml` under project.generator); read its CLAUDE.md and use its skills.

## Layout
- `anime-project.yaml`: defaults (presets, format, tools) and tuning overrides
- `characters/<id>.yaml`, `places/<id>.yaml`: profiles (reference images and the lines every prompt prints), shared by every scene
- `seasons/<season>/season.yaml`, `seasons/<season>/episodes/<ep>/episode.yaml` (planning)
- `seasons/<season>/episodes/<ep>/<scene>/`: `scene.yaml` (the scene's plan), `shotlist.yaml` (clips → shots → beats for Kling) and its builds `v1/`, `v2/`...
- `scenes/`: standalone scenes that don't belong to an episode
- `tuning/results.yaml`: the results log with verdicts, issues and 1-10 scores (`animegen.py log`, `animegen.py suggest`)
- `tuning/lessons.yaml`: lessons being tested here (testing / confirmed / rejected / promoted; scope project or generator)
- `tuning/prompts/`: the exact prompt each logged clip used
- `examples/`: approved clips saved with `animegen.py example`
- `tuning/upstream/`: written by `animegen.py promote`, a proposal for the generator baseline

## Rules
- Never generate images or video; draft only.
- After every reviewed clip, log the result with scores so the tuning improves; this project is the working copy, the generator is the baseline.
- Commit plans, profiles and shot lists; keep clips and builds out of git (large files).
