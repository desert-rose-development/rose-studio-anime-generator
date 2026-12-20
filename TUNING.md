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

## Baseline and working copy
- **The generator repo is the baseline.** `rules/*.yaml`, `rules/fixes.yaml`, `reference/lessons.md` and `examples/prompts/` hold what is true for every project.
- **The project is the working copy.** `anime-project.yaml` (tuning), `tuning/results.yaml` (the log), `tuning/lessons.yaml` (lessons being tested), `tuning/prompts/` (the exact prompt each logged take used) and `examples/` (approved takes).
- **Learning flows up.** The project learns from every logged take; `animegen.py promote` writes `tuning/upstream/UPSTREAM.md`, a proposal of what should move into the baseline.

Besides any `rules/rules.yaml` key, a tuning layer can change wording:
```yaml
tuning:
  block_extra: {faces: "an extra sentence added to the FACES block"}
  blocks: {sheet: "a full replacement for a block, to test against the baseline"}
  camera: {min_size_jump: 3}
  character_notes: {tilly: "added to Tilly's face line in every scene"}
```

## The loop
1. **Build and generate** a take.
2. **Log it** with a verdict, issues and scores (1-10):
```
animegen.py log spec.yaml --take 1 --verdict ok --issue faces-morph --score faces=5 --score weight=8 --score positioning=7 --note "Tilly younger in part 3"
animegen.py log spec.yaml --take 1 --part 3 --shot 2 --verdict rushed --issue rushed
```
   Scores: faces, bodies, positioning, weight, timing, camera, composition, style, effects. Issues and their fixes: `animegen.py issues` (from `rules/fixes.yaml`). Logging also saves the exact prompt and which wording changes were active, so results can be tied to wording.
3. **Suggest:** `animegen.py suggest` shows score averages (all and last 3), the weakest area, recurring issues and the fixes they call for. Timing needs 3+ samples of a beat type; an issue's fix is suggested once it has come back twice.
4. **Apply:** `animegen.py suggest --apply` writes the fixes into `anime-project.yaml` and adds each as a `testing` lesson in `tuning/lessons.yaml`.
5. **Judge the lesson.** After a few more takes, set it to `confirmed` (scores went up) or `rejected` (remove the tuning). Mark lessons that should hold everywhere `scope: generator`.
6. **Save good takes:** `animegen.py example spec.yaml --take 1 --name plateau-ambush-t1` copies the prompt, settings, a small sheet, the take's spec and its scores into `examples/`. Fill in what worked and what to avoid.
7. **Promote:** `animegen.py promote [--min 8]` writes `tuning/upstream/UPSTREAM.md` (settings that differ from the baseline, wording changes with their scores, confirmed and generator-scope lessons) and copies examples scoring 8+ into `tuning/upstream/examples/`. Apply it to the generator repo: rules into `rules/*.yaml`, lessons into `reference/lessons.md`, examples into `examples/prompts/`. Then mark those lessons `promoted` and remove the matching project tuning, since the baseline now has it.

Change one thing at a time where you can, so a score change has one cause.
