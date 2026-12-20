---
name: anime-scene
description: Turn one planned anime scene into a shot list for Kling 4.5 Preview with the anime-generator repo, together with the person: profiles for the cast and place, then clips of shots (each with its camera) made of one-action beats; lint, review and build the reference sheet and prompt. Drafts only, never generates.
---

# Anime scene: from plan to shot list

The repo does the consistent part: the reference sheet, the prompt format and the checks that catch what real generations taught us. Your job is the creative part, done **with** the person: the beats, the staging, the physical detail.

**Beats are king.** The scene's story is planned once (`scene.yaml`); what reaches Kling is its shot list: shots that hold the camera, beats that hold one action each. The style, the power, the exaggeration and how each fighter moves are written *into* the beats (verbs, cameras, consequences), not stated as rules for the whole fight.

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

## How a scene is laid out
- **Planning** (story only, written with anime-episode or here): the scene's folder holds `scene.yaml` (`scene_plan:` purpose, goal, conflict, turn, outcome, value shift, and the story **moments** in order as plain labels). Characters and places are **profiles** shared by every scene: `characters/<id>.yaml` (lock, moves_like, fighting_style, reference images, planning notes) and `places/<id>.yaml` (line, light, weather, reference image).
- **Implementation:** `shotlist.yaml` beside the plan: style, power, cast and place (by profile), props, fight rules, then **clips → shots → beats**.
  - A **clip** is one Kling generation.
  - A **shot** is one camera setup, cut to cut. Every shot has a `camera:` (framing, angle, whose shoulder, any move); `size`/`angle` are optional and let the checks catch weak cuts.
  - A **beat** is one action inside a shot (`dur`, `action`; optional `type: contact|hold`, `hit_size`, `effect`, `flash`, `impact_frame`, `voice`, and `camera:` only when the camera moves during that beat).
  - How often to cut is the style's call: a flurry can be several one-beat shots or one long shot riding along (`animegen.py guide` shows the style's rhythm).
- **Builds** go to `v1/`, `v2/`... beside the shot list, automatically; nothing is overwritten.

## The prompt
The sheet opener and panel map (built from the profiles' images); the art style with the place's light and weather; a short direction (the style's line, its allowed effects, faces acting like real actors, shots continuing from each other, one line on the power level); the character locks (lock, moves like, fights) with props and fight rules; then each shot: **"Shot N (time), camera: action"**, or the camera then its beats (Na, Nb) when a shot holds several; the sound. Story moments and planning never reach it.

## Writing beats
1. **One action per beat**, written vividly. Packing several makes Kling average them into mush. Consequence clauses after ';' are fine; a second action is not.
2. **Name who acts, then the result.** "The swing's momentum whips the mercenary round into a brutal spinning kick that slams into Bog's side", never "the boot slams into Bog".
3. **Cut on the action.** A reaction beat starts while the blow is still moving ("mid-swing, Bog springs back as the blade passes"), never after it has finished.
4. **The other fighter keeps moving.** In a counter beat, say what the attacker's body is still doing; a swing frozen so the counter can land reads as broken.
5. **Every blow has a physical consequence:** air ruffling cloth and grass, feet driven into the dirt, the defender shoved even when he deflects, bodies arcing and falling.
6. **Every hit gets one stylized impact sized to it:** sparks and grit (small), a ring of dust snapping out (medium), a ring blasting across the ground with a flash (big).
7. **Exaggerate the bodies, never the faces.** It's anime: every body and every motion is pushed (stretch into lunges, squash into landings, held extreme wind-ups, overshooting impacts), and each fighter's style is pushed to its extreme. Each fighter's profile has `moves_like` (how the body moves: "a frog: huge springing bounds, deep squashed crouches") and `fighting_style` (how they fight: "never meets a sword head-on, redirects it and slips inside"); write every verb to match, pushed as far as the shot list's `exaggeration` says (`animegen.py guide` spells it out). Faces act like real human actors: small and true; that one line is printed for the whole clip.
8. **Styles live in the verbs.** The big one heaves, hacks, lumbers; the small one darts, slips, deflects. Never "clash", "block" or "trade blows" for a fighter who doesn't meet blows head-on. Weapons have weight: a dagger redirects a sword.
9. **Aim like a fighter.** Strikes aim to kill (centre mass or the head) and come from where the target is; against a small fighter they angle down. Every blow is loaded first, at the speed the blow needs; momentum carries each move into the next.
10. **Thrown bodies obey gravity and keep their direction:** they arc, drop, bounce and skid, away from whoever hit them, on the same screen side, filmed from the side.
11. **Every device earns its place.** Choose from the menu on purpose, one device per beat, with a reason. Slow motion and "oh shit" moments are rationed; stakes land on the person at risk.
12. **Places change only because the action moves them,** and every place has weather unless you choose stillness (`weather: none`).
13. **Power and effects are choices:** the scene's `power:` (0-100, default from the style) sets how much the world breaks; glowing blades and stylized effects are fine when the person wants them, written into the beats. Damage scales with power.
14. **Props have a grip and one shape;** wounds come from blows we see.
15. **The beats fill the clip** (`settings.txt` gives the duration), or Kling invents its own ending.

## The menu
- **Devices from the studies:** `reference/studies/` breaks show and Kling clips down shot by shot; its README is the menu of devices per style, each with the study behind it. Use them as choices for individual beats, never as prompt text.
- **Set pieces:** `animegen.py setpieces --style <preset>` lists ready-made runs of cuts (a shot-list entry `setpiece: <id>` with `slots`, `why:` and optional `overrides`/`skip`). Each expands into one shot per cut, each with its camera; rewrite any that doesn't fit the scene.

## Steps
1. **Find the project and the scene's folder** (`seasons/<s>/episodes/<ep>/<scene>/`, made by anime-episode; or `animegen.py new scene <id> --dir <folder>` for a plan and an empty shot list). Check settings with `animegen.py tuning <shotlist>`.
2. **The plan:** read `scene.yaml`; if it's thin, settle with the person what the scene is for and its moments. Story stays there.
3. **The profiles:** every character in the cast and the place need one (`animegen.py new character <id> --dir characters`, `new place <id> --dir places`): reference images (full body, face; the setting) and the three printed lines (lock, moves_like, fighting_style). Write or update them with the person; they're shared by every scene.
4. **Ask** (see Working with the person) what they picture: who wins, the coolest moment, the style's rhythm (long riding shots or quick cuts).
5. **Outline** the shots and beats in plain words and get approval.
6. **Write the shot list.** Run `animegen.py guide <shotlist>` first and write what it says into the beats.
7. **Review it with the person** (anime-scene-review): every shot and beat, one at a time, before any generation.
8. **Lint until clean:** `animegen.py lint <shotlist>`. Fix the shot list, never the outputs. Treat warnings as questions.
9. **Build:** `animegen.py build <shotlist>` writes the next `vN/` with `sheet.png`, `prompt.txt`, `settings.txt` (the exact duration) and `manifest.yaml` (a clip-N folder each when there are several clips).
10. **Deliver:** the folder, the sheet, the prompt and the duration. Read the prompt once as if you were Kling: one clear picture per shot?
11. **Review loop:** when a clip comes back, use `anime-review`.
12. **Hand off to editing** (anime-scene-edit) with the good stretches marked.

