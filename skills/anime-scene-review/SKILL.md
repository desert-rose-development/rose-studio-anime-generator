---
name: anime-scene-review
description: Walk the person through a scene's shot list one shot and beat at a time BEFORE it goes to Kling. Shows each in full (time, camera, action, effects, sound), asks whether it matches the vibe and what small changes they want, edits the shot list, lints and builds the next version. Use when a scene spec is drafted or changed and before the person generates; also when they ask to go over, check or tweak the beats.
---

# Review a shot list, one beat at a time

Beats are king: the clip is only as good as each shot and beat. This review happens before a generation, so a bad beat costs a sentence, not a clip. (`anime-review` is the other review: it looks at a clip that came back.)

`$ROOT` is the anime-generator folder; run its commands as `python3 -I $ROOT/generator/animegen.py ...`.

## Hard rule
Never submit image or video generation jobs. The person generates everything.

## 1. Set up
- Find the scene's `shotlist.yaml` and the clip (ask only if it isn't obvious). Glance at `scene.yaml` for what the scene is for and its moments.
- `animegen.py beats SHOTLIST --take N`: every shot with its camera and sound, and every beat in it (time, action, effects).
- `animegen.py guide SPEC`: what the style, power and exaggeration ask of the beats, and how each fighter moves. Use it to spot beats that undersell the style; never paste it into the spec.
- Tell the person in one line how many shots and beats there are and that you'll go one at a time.

## 2. One beat at a time
For each beat, in order (a shot's camera is shown with its first beat):
1. **Show it in full**, as its card says, in plain words:
   > **Shot 5, beat 1 (2.5-3.0 s, 0.5 s): hit**
   > **Camera:** hard cut, low angle from behind Bog; jolts once on the contact.
   > **Action:** the bald mercenary hacks down with his whole weight; Bog's angled dagger sends the blade skidding off in a gold star-burst of sparks, the weight driving his feet into the gravel.
   > **Sound:** a hard ring of steel.
2. **Add at most one note of your own**, only when it helps: a weaker verb than the fighter's style calls for, a missing consequence or impact, two actions in one beat, a cut that doesn't change perspective, a beat that contradicts the one before. Skip the note when the beat is fine.
3. **Ask** with a short question card (AskUserQuestion), for example:
   - Does this beat match the vibe? (Yes / Close, small change / No, rethink it)
   - Offer 2-3 concrete small changes as options when you have them (a different angle, a bigger consequence, a shorter or longer beat, a stronger verb). The person can always type their own.
4. **Apply what they choose to the shot list at once** (the shot's `camera`/`size`/`angle`, or the beat's `action`, `dur`, `effect`; splitting a beat into its own shot means a new camera and a cut), then move to the next beat. Keep a running list of what changed.

Keep the pace up: one beat per question card. If the person says "rest are fine" or "skip ahead", stop asking and go to step 3. If a change to one beat breaks the next (positions, who holds what, which way someone flies), say so when you reach that beat.

When a beat needs more than a small change, say so plainly and offer to rewrite just that beat (two or three options), not the scene.

## 3. Wrap up
1. Read the changed beats back in one short list.
2. `animegen.py lint SHOTLIST` until clean; treat warnings as questions for the person, not orders.
3. `animegen.py build SHOTLIST`: it writes the next version folder (`v1`, `v2`...) on its own; nothing is overwritten.
4. Deliver: the folder, the duration from `settings.txt`, and anything to watch for in the clip.

## What not to do
- Don't review the story, the episode or the season here (that's the plan); this is about the shots and beats on screen.
- Don't add scene-wide rules to fix a beat; fix the beat.
- Don't rewrite beats the person approved.
