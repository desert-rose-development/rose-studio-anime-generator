# Status and what we've learned (2026-12-20)

Read this first in a new chat. It is the short version of a long night of tests on Kling 4.5 Preview.

## Where things stand
- **Scenes are shot lists** (`shotlist.yaml`: clips → shots → beats; `generator/takes.py`, `beats_prompt`). The build writes prompts in the format of the person's known-good owlbear prompt (kept in the bog-and-tilly project under `references/known-good/`):
  1. the reference-sheet opener; the sheet has **no numbers** and panels are named by position;
  2. one art-style line (`art_style` in the preset), the place's light and weather;
  3. a short direction paragraph: the style's anime grammar (`direction` in `rules/style_profiles.yaml`), its allowed effects, how faces act, the continuity sentence and one short power line (weight, exaggeration and camera language go into the beats; `animegen.py guide` lists them);
  4. short character locks (`lock:`, `moves_like`, `fighting_style` from the profiles), the props and fight rules, and a "Keep in mind" line from logged fixes;
  5. each shot, timed, with its camera, made of **beats** (1a, 1b...): one vividly written action each, with its physical consequence after a ';';
  6. a sound line.
- The old method (`spec.yaml` takes and parts, the long `topics`/`cards` layouts, numbered sheets, storyboard frames, signature devices, fight-grammar patterns) was removed on 2026-12-20; old specs are refused with a message to rewrite them as shot lists.
- First good result: the bog-and-tilly weight test v5 (beats layout). Its notes: a random slide between beats (fixed by the continuity sentence) and an awkward forearm cut (replaced).
- Tests: `python3 -I tests/test_lint.py` (56 checks, all on the shot-list example).

## The lessons (most important first)
1. **It is all about the beats.** One action per sub-beat, written vividly, with an exact shot. Packing several actions into one shot makes Kling average them into mush.
2. **Name who acts, then what happens.** "The boot slams into Bog" leaves Kling guessing; "the swing's momentum whips him round into a spinning kick that slams into Bog's side" doesn't.
3. **Cut on the action.** A reaction beat starts while the blow is still moving.
4. **The other fighter keeps moving.** In a counter beat, say what the attacker's body is still doing.
5. **Every blow has a physical consequence**: air ruffling cloth and grass, feet driven into the dirt, the defender shoved even when he deflects, bodies arcing and falling.
6. **Every hit gets one stylized impact sized to it**: sparks and grit, a dust ring snapping out, a ring blasting across the ground with a flash for the biggest.
7. **Fighting styles live in the verbs**, not on the character cards: the big one heaves, hacks, lumbers; the small one darts, slips, deflects. Never "clash" or "block" for a fighter who doesn't meet blows head-on.
8. **Weapons have weight**: a dagger redirects a sword, never blocks it.
9. **Thrown bodies fly away from whoever hit them**, on the same screen side, filmed from the side, never from across the line.
10. **The beats must fill the clip**, or Kling invents its own ending.
11. **Short isn't the point; focus is.** A 454-word prompt with vague beats was worse than our long one. The owlbear prompt (~970 words) works because nearly every word describes what's on screen.
12. **The studies (`reference/studies/`) are a menu**, one device per beat chosen on purpose, not rules pasted into the prompt.
13. **Style comes from pictures.** A generated keyframe once pulled the look away from Frieren; the sheet's setting panel carries the look.
14. **Beats are king** (2026-12-20): style, power, exaggeration, weight and camera language are written into each sub-beat (`animegen.py guide` lists them), not printed as rules for the whole fight. The prompt keeps the art style, the style's direction line, continuity, one line on faces (they act like real human actors; everything else is exaggerated), the character locks (`lock`, `moves_like`, `fighting_style`, props, `fight_rules`), the beats and the sound.
15. **Planning is not the scene** (2026-12-20): story fields live in the episode and season; a beats scene needs characters with a lock, parts with sub-beats, and sub-beats with a framing, one action and a duration. The sheet carries the looks. Beats prompts warn past 10,000 characters. `anime-scene-review` walks the person through every sub-beat before a generation.
16. **Shots and beats are king; planning feeds them** (2026-12-20): a scene's folder holds its plan (`scene.yaml`: story and moment labels, never printed) and its `shotlist.yaml` (clips → shots → beats). A clip is one generation; a shot is one camera setup (every shot has `camera:`); a beat is one action under that camera. Character and place profiles (`characters/`, `places/`) carry the reference images and the printed lines (lock, moves_like, fighting_style; light, weather) for every scene. How often to cut is the style's call. Builds go to `v1`, `v2`... and never overwrite.
17. **Work with the person**: ask what they picture before proposing beats, send a plain beat outline for approval before building, ask once when a note could mean two things, test small (6-13 s) before full takes.

## Done since (2026-12-20, later)
- Logged fixes now reach beats prompts as a "Keep in mind" line; character notes go into the character locks.
- The scene skill is rewritten around the beats format (ask, outline, sub-beats, the menu).
- All set pieces are one-action sub-beats with a stylized impact on every hit; a test runs every one through the beats checks.
- Every preset has an `art_style` line; unstudied styles have a marked direction paragraph.
- `examples/bog-and-tilly/episodes/ep01/weight-test` is the shot-list example (the weight test v10, with profiles and placeholder images), covered by the tests.
- Old method removed (2026-12-20): about 900 lines of generator code, `rules/blocks.yaml`, `rules/patterns.yaml`, the keyframe templates, `reference/keyframes.md`, `reference/kling-prompts.md`, the old example scenes, and the old-only preset fields and settings. The real weight-test shot list builds the same prompt and sheet as before.

## Next jobs
- Rewrite the plateau ambush as a shot list (its plan and profiles are in place).
- Study the unstudied styles (avatar, castlevania, dandadan, mob-psycho-100) before trusting their directions.
- The plateau ambush's old `spec.yaml` (in the project) is the only written version of its beats: use it as notes for the rewrite.
