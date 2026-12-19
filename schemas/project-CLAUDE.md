# PROJECT_NAME: an anime project for anime-generator

This repo holds the story and assets: seasons, episodes, scenes, character and place art, and the tuning learned from real generations. The tools live in the separate anime-generator repo (path in `anime-project.yaml` under project.generator); read its CLAUDE.md and use its skills.

## Layout
- `anime-project.yaml`: defaults (presets, format, tools) and tuning overrides
- `characters/`, `places/`: reference images and design sheets
- `seasons/<season>/season.yaml`, `seasons/<season>/episodes/<ep>/episode.yaml`, scene specs beside each episode
- `scenes/`: standalone scenes that don't belong to an episode
- `tuning/results.yaml`: the results log (`animegen.py log`, `animegen.py suggest`)

## Rules
- Never generate images or video; draft only.
- After every reviewed clip, log the result so the tuning improves.
- Commit approved keyframes and specs; keep clips out of git (large files).
