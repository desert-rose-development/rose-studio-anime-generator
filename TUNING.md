# Tuning

Every number the generator uses can be tuned without touching the generator: beat minimums, clip tails, the reference-sheet handle, prompt limits, rhythm targets, the keyframe budget, story structures.

## Layers (later wins)
1. **Generator defaults:** `rules/rules.yaml` and `rules/story.yaml`.
2. **Project:** `tuning:` in your project's `anime-project.yaml`. Applies to every spec in the project repo.
3. **Spec:** a `tuning:` block at the top of a season, episode or scene spec.
4. **Take or part:** `tuning:` on a take (`sheet_handle`, `tail`) or on a part (`beat_minimums`).

Any key in `rules/rules.yaml` can be overridden; story rules go under `story:`. To change the wording of a prompt block (force, physicality, camera...), override it in a preset's `blocks:` or a scene's `blocks:`, or edit `rules/blocks.yaml`.

```yaml
tuning:
  beat_minimums: {exchange: 2.5, forming: 3.5}
  tail: 0.75
  sheet_handle: 1.0
  exaggeration_default: strong
  allow_default: [smears]
  prompt: {warn_chars: 2000}
  rhythm: {first_hit_by: 6}
  keyframe: {fresh_budget: 3}
  story:
    episode:
      structures:
        cold-open-action: [cold-open, threat, turn, climax, sting]
```

See what's in effect: `animegen.py tuning <spec>` (also printed in every plan.md).

## Learning from results
After reviewing a clip, log how it came out:
```
animegen.py log spec.yaml --take 1 --part 3 --shot 2 --verdict rushed --issue rushed --note "the block happened too fast"
animegen.py log spec.yaml --take 1 --verdict ok --clip clips/take-01.mp4
```
Verdicts: `rushed`, `ok`, `slow`, `failed`. Issues: rushed, skipped, static, style-drift, faces-morph, white-streaks, black-blobs, sides-flipped, sheet-shown, extra-limbs, wrong-character.

The log lives in the project at `tuning/results.yaml`. Then:
```
animegen.py suggest            # proposes new beat minimums from your results, lists recurring issues
animegen.py suggest --apply    # writes the timing changes into anime-project.yaml
```
It needs 3+ samples of a beat type before suggesting. A type rushed a third of the time or more gets its minimum raised above the longest rushed beat; a type that's mostly slow with no rushes gets it lowered.

Recurring issues that aren't timing (streaks, morphing faces) point at wording: fix them with a banned word, a preset change or a template change, and add a test.
