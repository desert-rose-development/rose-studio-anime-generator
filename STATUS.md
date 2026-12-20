# Status and what we've learned (2026-12-20)

Read this first in a new chat. It is the short version of a long night of tests on Kling 4.5 Preview.

## Where things stand
- **New scenes use `layout: beats`** (`generator/takes.py`, `beats_prompt`). It writes prompts in the format of the person's known-good owlbear prompt (kept in the bog-and-tilly project under `references/known-good/`):
  1. the reference-sheet opener; the sheet has **no numbers** and panels are named by position;
  2. one art-style line (`art_style` in the preset), the place's light and weather;
  3. a short direction paragraph of anime grammar (`direction` in `rules/style_profiles.yaml`), the style's effects, the physical-weight and continuity sentences, the camera language and the power level;
  4. short character locks (`lock:` on each character) and the props;
  5. each part as a timed **Shot** made of **sub-beats** (1a, 1b...): a framing and one vividly written action, with its physical consequence after a ';';
  6. a sound line.
- The old long layouts (`topics`, `cards`) still build for older scenes. Scenes written before the one-action rule carry `one_action: false`.
- First good result: the bog-and-tilly weight test v5 (beats layout). Its notes: a random slide between beats (fixed by the continuity sentence) and an awkward forearm cut (replaced).
- Tests: `python3 -I tests/test_lint.py` (94 pass).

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
14. **Work with the person**: ask what they picture before proposing beats, send a plain beat outline for approval before building, ask once when a note could mean two things, test small (6-13 s) before full takes.

## Done since (2026-12-20, later)
- Logged fixes now reach beats prompts as a "Keep in mind" line; character notes go into the character locks.
- The scene skill is rewritten around the beats format (ask, outline, sub-beats, the menu).
- All set pieces are one-action sub-beats with a stylized impact on every hit; a test runs every one through the beats checks.
- Every preset has an `art_style` line; unstudied styles have a marked direction paragraph.
- `examples/.../weight-test` is the beats-format example, covered by the tests.

## Next jobs
- Rewrite the plateau ambush takes in the beats format, from a beat outline the person approves.
- Study the unstudied styles (avatar, castlevania, dandadan, mob-psycho-100) before trusting their directions.
- Cut long-layout blocks and checks that the beats format no longer needs, once a few more beats takes are reviewed.
