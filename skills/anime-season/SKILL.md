---
name: anime-season
description: Plan a character-driven anime season (wants, needs, flaws, arcs, theme, season plot points, setup and payoff ledger, episode list) with the anime-generator repo. Drafts only.
---

# Anime season generator

Seasons are **story and character driven**: the plot exists to pressure each character's flaw until they change. `$ROOT` is the repo root (`${CLAUDE_PLUGIN_ROOT}` when installed as a plugin).

## Steps
1. **Read** `$ROOT/fundamentals/story-season.md` and, for new characters, `character-design.md` (shape language, silhouette, identity markers, colour contrast across the cast).
2. **Start the spec:** `python3 -I $ROOT/generator/animegen.py new season <id> --dir <folder>`.
3. **Interview, characters first** (AskUserQuestion where choices help):
   - Each main character's want, need, flaw, wound and arc (start, midpoint, end), and arc type (positive, flat, negative). Existing material (a campaign, character sheets) is a source, not a limit.
   - Key relationships and how each should change.
   - The theme in one sentence, and the season question.
   - Length (episodes) and how big or quiet each episode should feel.
   - Look and format (presets, phone or desktop), so scene stubs inherit them.
4. **Design the plot to attack the flaws:** place the plot points (hook, lock-in, midpoint, dark moment, climax, resolution) in episodes, each saying whose flaw or want it pressures. Give every main character a focus episode. Plant setups early and pay them off later.
5. **Write the episode list:** each with an A plot, a B plot, focus characters, arc beats (who changes, how), a register mix (alternate big and quiet episodes) and an ending hook.
6. **Lint until clean:** `animegen.py lint season.yaml`. **Build:** `animegen.py build season.yaml` writes `out/season.md`, the season bible.
7. **Deliver** season.md. Then plan episodes with the anime-episode skill, usually episode 1 first.

Keep the person's characters theirs: ask before inventing major backstory, and mark invented material as a suggestion.
