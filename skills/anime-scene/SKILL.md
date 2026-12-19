---
name: anime-scene
description: Plan one anime scene for AI video (Kling, keyframes from Flow) with the anime-generator repo: interview, write a scene spec, lint it and build the keyframe and Kling prompts. Drafts only, never generates.
---

# Anime scene generator

The repo does the consistent part: templates assemble prompts, and the linter enforces the rules. Your job is the creative part: the interview, the story, the staging, the acting, and writing it all into a spec.

`$ROOT` below is the repo root (`${CLAUDE_PLUGIN_ROOT}` when installed as a plugin).

## Hard rule
Never submit image or video generation jobs. Read-only Kling calls (who_am_i, element_list, element_get, skill_catalog, query_membership_and_credits) are fine. The person generates everything.

## Steps
1. **Read first:** `$ROOT/fundamentals/README.md`, `scene-engagement.md`, and the craft files a shot needs (framing, staging, acting, fight-choreography). Run `python3 -I $ROOT/generator/animegen.py presets` for preset and device ids.
2. **If the scene comes from an episode**, start from its stub (made by `build episode.yaml --stubs`); the goal, conflict, turn, outcome, hook and value shift are already set. Otherwise start one: `animegen.py new scene <id> --dir <folder>`.
3. **Interview** (skip what the stub or the person already answered), in rounds, with AskUserQuestion where it helps:
   - Presets (multi-select, then roles: one look; quiet, action and effects direction).
   - Story: what happens, goal, conflict, the turn, the outcome, the hook in the first 1-3 seconds, the ending image.
   - Characters: references, acting profiles (posture, moves, effort, emotion, never, arc in this scene). Enemies without references get a design image first.
   - Format and tools: phone (9:16) or desktop (16:9); Kling mode; Flow or Kling for keyframes; editor; saved Elements.
4. **Write the spec.** Every shot gets a job and a purpose sentence, a register with 2+ signature devices, size and angle (change hard across cuts), who is in frame, the cheapest consistent start method (chain, crop, insert, edit, intro-sheet; fresh only for a new angle or place, 2-4 per scene), a static keyframe, beats with types and durations, the four parts of weight on every hit, acting per character, an end state and a cut reason. Quote any text that contains commas inside `{...}`.
5. **Lint until clean:** `python3 -I $ROOT/generator/animegen.py lint <spec.yaml>`. Fix errors in the spec, never by editing the outputs. Treat warnings as questions: fix them or say why not.
6. **Build:** `animegen.py build <spec.yaml>`. It writes `out/plan.md` and, per shot, `start_frame.md` (Flow ingredients and prompt, or the chain/crop/sheet command), `kling_prompt.txt` and `settings.txt`.
7. **Deliver:** send plan.md, then walk the person through the first keyframe. Make sheets and extract frames for them with the image commands (`intro-sheet`, `sheet`, `last-frame --crop`, `contact-sheet`).
8. **Review loop:** when a clip comes back, make a contact sheet, compare with the beats, and fix the spec (timing, wording, start frame). Record what worked in the shot's `status` and notes. If a rule keeps failing, propose a change to `rules/rules.yaml` or a preset so the fix sticks.
9. **Hand off to editing** (the anime-scene-edit skill, if installed) once the shots are approved.
