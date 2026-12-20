---
name: anime-scene
description: Plan one anime scene for Kling 4.5 Preview with the anime-generator repo, together with the person: ask what they picture, agree a beat outline, write the scene spec in the beats format, lint it and build the reference sheet and prompt. Drafts only, never generates.
---

# Anime scene generator (beats format)

The repo does the consistent part: the reference sheet, the prompt format and the checks that catch what real generations taught us. Your job is the creative part, done **with** the person: the story, the beats, the staging, the physical detail.

`$ROOT` is the repo root (`${CLAUDE_PLUGIN_ROOT}` when installed as a plugin).

## Hard rule
Never submit image or video generation jobs. Read-only Kling calls (who_am_i, element_list, element_get, skill_catalog, query_membership_and_credits) are fine. The person generates everything.

## Read first
`$ROOT/STATUS.md` (where things stand and the lessons in order of importance). The project's known-good prompts, if it keeps them (`references/known-good/`): the format to imitate. `$ROOT/reference/studies/README.md` for the menu of devices. `$ROOT/fundamentals/README.md` for story craft when the scene needs it.

## Working with the person
Planning is collaborative. The person has their own ideas and knows when one is bad. Draw those ideas out, add options and craft, and build what you agree on together. Never plan a scene alone and present it as done.
- **Ask before proposing.** What is the scene for, what do they already picture (a moment, a shot, who wins, what should feel cool), what does this generation test?
- **Propose options, then narrow.** Two or three directions or candidate beats, what each buys; they pick, cut and add. Flag any beat you invented.
- **Beat outline first.** One plain line per beat: who does what, the strike and its line, what it hits or breaks, its stylized impact. Build only after they approve it. A bad beat caught in a paragraph is free; caught in a clip it costs a generation.
- **When a note could mean two things, ask once.** Never guess and build on the guess.
- **Test small.** Prove a new idea in a 6-13 s test (two characters, one place, one variable) before a full take.
- **Reviews are strict** (`anime-review`): check frames at full resolution before calling a problem; score against the known-good clips and the studies, not the last clip.

## The prompt format: `layout: beats`
The build writes, in order: the reference-sheet opener; a panel map by position (the sheet has no numbers); one art-style line with the place's light and weather; a direction paragraph (the style's anime grammar, its allowed effects, the physical-weight, continuity and camera sentences, the power level); short character locks (`lock:`) and props; a "Keep in mind" line from logged fixes; each part as a timed **Shot** made of **sub-beats** (1a, 1b...); a sound line. Nothing else goes in: every word should describe what is on screen.

A **Shot** is one story moment (the exchange; the break; the big swing and kick; the flight). A **sub-beat** is one cut: its framing and one action.

Sub-beat fields: `shot:` (a free framing line, "Hard cut on the swing, low angle") or `size`/`angle`/`camera`; `action:` (who acts first, then what happens; the physical consequence after a ';'); `dur`; for hits `type: contact`, `strike`, `hit_size`; optional `effect`, `light`, `flash: true`, `impact_frame: true`, `voice`, `continues: true` (the same shot carries on, no cut); `blocking` for the checks (not printed).

## Writing beats
1. **One action per sub-beat**, written vividly. Packing several makes Kling average them into mush. Consequence clauses after ';' are fine; a second action is not.
2. **Name who acts, then the result.** "The swing's momentum whips the mercenary round into a brutal spinning kick that slams into Bog's side", never "the boot slams into Bog".
3. **Cut on the action.** A reaction beat starts while the blow is still moving ("mid-swing, Bog springs back as the blade passes"), never after it has finished.
4. **The other fighter keeps moving.** In a counter beat, say what the attacker's body is still doing; a swing frozen so the counter can land reads as broken.
5. **Every blow has a physical consequence:** air ruffling cloth and grass, feet driven into the dirt, the defender shoved even when he deflects, bodies arcing and falling.
6. **Every hit gets one stylized impact sized to it:** sparks and grit (small), a ring of dust snapping out (medium), a ring blasting across the ground with a flash (big).
7. **Styles live in the verbs.** The big one heaves, hacks, lumbers; the small one darts, slips, deflects. Never "clash", "block" or "trade blows" for a fighter who doesn't meet blows head-on. Weapons have weight: a dagger redirects a sword.
8. **Aim like a fighter.** Strikes aim to kill (centre mass or the head) and come from where the target is; against a small fighter they angle down. Every blow is loaded first, at the speed the blow needs; momentum carries each move into the next.
9. **Thrown bodies obey gravity and keep their direction:** they arc, drop, bounce and skid, away from whoever hit them, on the same screen side, filmed from the side.
10. **Every device earns its place.** Choose from the menu on purpose, one device per beat, with a reason. Slow motion and "oh shit" moments are rationed; stakes land on the person at risk.
11. **Places change only because the action moves them,** and every place has weather unless you choose stillness (`weather: none`).
12. **Power and effects are choices:** the scene's `power:` (0-100, default from the style) sets how much the world breaks; glowing blades and stylized effects are fine when the person wants them, written into the beats. Damage scales with power.
13. **Props have a grip and one shape;** wounds come from blows we see.
14. **The beats fill the clip** (`settings.txt` gives the duration), or Kling invents its own ending.

## The menu
- **Devices from the studies:** `animegen.py patterns --style <preset>` lists the fight grammar for a style with the study behind each device; `reference/studies/` has the full write-ups. Use them as choices for individual beats, never as prompt text.
- **Set pieces:** `animegen.py setpieces --style <preset>` lists ready-made runs of sub-beats (a shot entry `setpiece: <id>` with `slots`, `why:` and optional `overrides`/`skip`). Each expands into sub-beats in the beats format; rewrite any sub-beat that doesn't fit the scene.

## Steps
1. **Find the project:** specs live in the person's project folder (with `anime-project.yaml` for defaults and tuning). If there's none, offer `animegen.py new project <name>`. Check settings with `animegen.py tuning <spec>`.
2. **Ask** (see Working with the person), in short rounds; AskUserQuestion where choices help. Settle: what the scene is for, presets (look, action), format (9:16 or 16:9), power, characters and their fighting styles, the place and its weather.
3. **Outline** the beats in plain words and get approval.
4. **Write the spec** (`animegen.py new scene <id> --dir <folder>` starts one with `layout: beats`):
   - **Sheet:** a full-body and a face panel for every main character, the setting panel (the look of the film comes from the pictures), nothing else. No storyboard panels unless the person asks.
   - **Characters:** `lock:` (one or two sentences: the look at any distance, size against the others, how they fight), `fighting_style`, `identity`, `height`; props with grip and size in `scene.props`.
   - **Takes, parts, sub-beats:** one take per generation; one part per story moment; sub-beats as above.
5. **Lint until clean:** `python3 -I $ROOT/generator/animegen.py lint <spec.yaml>`. Fix the spec, never the outputs. Treat warnings as questions.
6. **Build:** `animegen.py build <spec.yaml>` writes per take `sheet.png` (no numbers), `prompt.txt`, `settings.txt` (the exact duration) and `manifest.yaml`.
7. **Deliver:** the sheet, the prompt and the duration. Read the prompt once yourself as if you were Kling: one picture per sub-beat?
8. **Review loop:** when a clip comes back, use `anime-review`. Recurring problems go into the project's tuning (`suggest --apply`); logged fixes reach the next prompt's "Keep in mind" line. Change one thing per generation where you can.
9. **Hand off to editing** (anime-scene-edit) with the good stretches marked.

Older scenes in the long layouts (`topics`, `cards`) still build; their specs carry `one_action: false` until rewritten.
