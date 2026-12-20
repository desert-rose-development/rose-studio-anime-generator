---
name: anime-scene
description: Plan one anime scene for Kling 4.5 as long takes from a numbered reference sheet, with the anime-generator repo: interview, write the scene spec, lint it and build the sheet, storyboard frames and take prompts. Drafts only, never generates.
---

# Anime scene generator (long takes)

The repo does the consistent part: it assembles the sheet and long take prompts from rule blocks, and the linter enforces what we've learned. Your job is the creative part: the interview, the story, the staging, the acting, the physicality, and writing it all into the spec.

`$ROOT` is the repo root (`${CLAUDE_PLUGIN_ROOT}` when installed as a plugin).

## Hard rule
Never submit image or video generation jobs. Read-only Kling calls (who_am_i, element_list, element_get, skill_catalog, query_membership_and_credits) are fine. The person generates everything.

## Read first
`$ROOT/reference/lessons.md` (what real generations taught us), `$ROOT/reference/kling-prompts.md` (the take method), `$ROOT/fundamentals/README.md` and `scene-engagement.md`, plus the craft files a scene needs (staging, acting, fight-choreography, animation-principles). Run `python3 -I $ROOT/generator/animegen.py presets` for preset and device ids.

## Steps
1. **Find the project:** specs live in the person's project folder (with `anime-project.yaml` for defaults and tuning). If there's none, offer `animegen.py new project <name>`. Check settings with `animegen.py tuning <spec>`.
2. **Start the spec:** from an episode stub (`build episode.yaml --stubs`), or `animegen.py new scene <id> --dir <folder>`.
3. **Interview** what isn't settled, in rounds (AskUserQuestion where choices help):
   - Presets (one look; quiet, action and effects direction), exaggeration (subtle, strong, extreme), allowed effects (smears, speed lines, flash frames).
   - Story: genre and audience ("not a children's cartoon" matters for faces), the scene's device in a few words, goal, conflict, hook in the first second, turn, climax, outcome, ending image.
   - Characters: reference images (full body and a face close-up for every main character), age, colours, face in words, physicality (mass, build, how they move, land and get thrown), who they are in action, voice.
   - Format: phone (9:16) or desktop (16:9).
4. **Write the spec:**
   - **Sheet:** character and face panels for everyone; storyboard panels for first frames or individual shots that need exact staging (a shot's `storyboard:` key), with `make:` blocks for any not made yet (static, at most three characters).
   - **Takes:** group parts that must match into one take (up to 45 s including a 3 s sheet handle). Split takes at natural breaks: a new place, a time jump, a total change of angle.
   - **Parts:** job and purpose, register and 2+ devices, context, who is in frame and who enters, positions, first frame with its meaning, wounds gained.
   - **Examples first:** read `$ROOT/examples/prompts/*/example.yaml` and the project's `examples/*/example.yaml`; reuse the shot wording and structure of high-scoring takes with the same preset or kind of scene, and avoid what their `avoid` says.
   - **Characters:** `identity` markers that read at any distance (hair shape, a cloak, a weapon), an `age`, a `face` that says what the face is never (eye size, cuteness), two face panels for main characters when there's an expression sheet (neutral and the key emotion), and props with a size relative to the body.
   - **Set pieces first:** build action from set pieces (`animegen.py setpieces --style <preset>`; rules/setpieces.yaml) and hand-write only the shots no set piece covers. Set `patterns: style` on the scene for the style's FIGHT GRAMMAR (rules/patterns.yaml, rules/style_profiles.yaml). The studies behind them are in `$ROOT/reference/studies/`.
   - **Shots:** `size` and `angle` for every shot (every cut jumps two sizes or moves the camera 45 degrees or more), a `camera` move from rules/camera.yaml (follow, track, ride-in, orbit...), `blocking` for every body (third, depth, facing, distance in body lengths, stance), durations at or above the minimums, hits with all four parts, and reactions that **move someone**. Go heavy on physical detail: what the ground does, what the cloth does, how far bodies travel. Keep movement along the line between the sides; give anyone who must stay put a rule. Describe effects at the size you want them.
   - Quote text containing commas inside `{...}`.
5. **Lint until clean:** `python3 -I $ROOT/generator/animegen.py lint <spec.yaml>`. Fix the spec, never the outputs. Treat warnings as questions.
6. **Build:** `animegen.py build <spec.yaml>` writes `out/plan.md`, `out/storyboard_frames.md` (Flow prompts for missing frames), and per take `sheet.png` (or the command to build it once frames exist), `prompt.txt` and `settings.txt`.
7. **Deliver:** send plan.md, the sheet and the first take's prompt and settings. Make the hardest take first.
8. **Review loop:** when a take comes back, make a contact sheet (`animegen.py contact-sheet`) and detect cuts (ffmpeg scene detection), check the sheet hold, part timing, faces against the face panels, weight in every hit, screen sides and the look. Use the take's `out/take-N/manifest.yaml`: for each set piece at its times, say whether it worked, came out weaker, didn't happen or was overdone. Ask the person for scores 1-10 (faces, bodies, geography, weight, timing, camera, style, effects), propose your own from the contact sheet, and log it: `animegen.py log <spec> --take N [--part P --shot S] --verdict rushed|ok|slow|failed [--issue X] [--score faces=7 ...]` (issue names: `animegen.py issues`). Fix the spec and rebuild. Recurring problems go into the PROJECT first (`suggest --apply`, `tuning/lessons.yaml` as `testing`), never only into one prompt and never straight into the generator. Change one thing at a time where you can. Every few takes, run `animegen.py suggest`, update lesson statuses, save approved takes with `animegen.py example`, and when lessons are confirmed run `animegen.py promote` and offer to apply `tuning/upstream/UPSTREAM.md` to the generator repo (see TUNING.md).
9. **Hand off to editing** (anime-scene-edit) with the good stretches of each take marked.
