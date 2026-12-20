---
name: anime-review
description: Review a generated Kling take against its plan and manifest, ask the person a few short questions, and log the result so the project and the plugin learn. Use whenever the person sends back a clip from a take the generator built.
---

# Review a take

Reviews are the only link between Kling and the plugin: every take that isn't reviewed teaches nothing. Keep it quick (about two minutes of the person's time) and structured.

`$ROOT` is the anime-generator folder; run its commands as `python3 -I $ROOT/generator/animegen.py ...`. Work on a copy of the clip, never the person's original.

## 1. Find what the take was meant to be
- The shot list and clip: ask only if it isn't obvious from the conversation.
- Read the build the clip came from: `vN/manifest.yaml` and `vN/settings.txt` beside the shot list (`vN/clip-N/` when the scene has several clips), and the "What to look at" list in `vN/plan.md`.

## 2. Look
1. `animegen.py cuts CLIP`: hard cuts and shot lengths. Very short "shots" (under 0.15 s) are flashes or impact frames, not cuts.
2. `animegen.py contact-sheet CLIP sheet.jpg --fps 4`, and a closer sheet around any moment that matters.
3. Check, in this order:
   - **Sheet hold:** how long the reference sheet stays on screen before the first cut (target: about the sheet handle).
   - **Timing:** each part's real start and end against the clock in the plan.
   - **Each set piece in the manifest**, at its times: did it happen as written? Mark it `worked`, `weaker` (happened, smaller or softer), `missing` (didn't happen) or `overdone` (bigger than written, or effects that weren't asked for).
   - **Faces** against the face panels, above all in close-ups; **identity markers** in wides.
   - **Screen sides and positioning** across every cut.
   - **Weight:** do hits move bodies and the ground; do blocks give.
   - **Camera:** does it move with the action; does every cut change perspective.
   - **Style and effects** against the style profile and the LOOK block.

## 3. Propose, then ask
Propose your read first, briefly, with timestamps, then ask with a short question card (AskUserQuestion, 2-4 questions at most):
- Scores 1-10 for faces, bodies, positioning, weight, timing, camera, composition, style, effects: offer your proposal and let them adjust. If they asked to score blind, ask before showing yours.
- The set-piece verdicts you're least sure of.
- Their **thoughts**: what they wanted against what they got, in their words ("the parry should knock Bog off his feet"). These are the richest data: they become new wording variants.
- Whether the take is approved (verdict `ok`) or needs another try (`failed`, `rushed`, `slow`).

Their answers always win over your proposal.

## 4. Log it, once
```
animegen.py log SHOTLIST --take N --verdict ok|rushed|slow|failed \
  --score faces=6 --score weight=8 ... \
  --setpiece x-block.v1=weaker --setpiece consequence-wide.v1=worked \
  --issue faces-morph --thought "the parry should knock Bog off his feet" --clip CLIP
```
Add `--build DIR` when the clip came from an older build than the newest (for example `--build v9`). Issue names: `animegen.py issues`. Logging also saves the exact prompt and the active wording (logged fixes).

## 5. Say what happens next
- Run `animegen.py suggest` and report in two or three lines: the weakest score, any fix it proposes, and whether to apply it (`suggest --apply`, project only).
- Turn each thought into one concrete change: a new wording variant of a set piece, a shot-list change, or a lesson to test in `tuning/lessons.yaml`.
- Recommend exactly one change for the next generation, so its effect can be seen.
- If the take scored 8+ on average and they approved it, offer `animegen.py example SHOTLIST --take N --name NAME`.
- Every few reviews, remind them that `promote` and updating the plugin is how cold builds get better.

Never generate anything yourself; the person generates.
