# Tuning

Every number the generator uses can be tuned without touching the generator: beat minimums, clip tails, the reference-sheet handle, prompt limits, rhythm targets, story structures.

## Layers (later wins)
1. **Generator defaults:** `rules/rules.yaml` and `rules/story.yaml`.
2. **Project:** `tuning:` in your project's `anime-project.yaml`. Applies to every file in the project repo.
3. **File:** a `tuning:` block at the top of a shot list, season or episode.

Any key in `rules/rules.yaml` can be overridden (including the prompt's fixed sentences under `beats:`); story rules go under `story:`.

```yaml
tuning:
  beat_minimums: {exchange: 2.5, forming: 3.5}
  tail: 0.75
  sheet_handle: 1.0
  exaggeration_default: strong
  allow_default: [smears]
  prompt: {warn_chars: 8000}
  rhythm: {first_hit_by: 6}
  story:
    episode:
      structures:
        cold-open-action: [cold-open, threat, turn, climax, sting]
```

See what's in effect: `animegen.py tuning <file>` (also printed in every plan.md).

## Baseline and working copy
- **The generator repo is the baseline.** `rules/*.yaml`, `rules/fixes.yaml`, `reference/lessons.md` and `examples/prompts/` hold what is true for every project.
- **The project is the working copy.** `anime-project.yaml` (tuning), `tuning/results.yaml` (the log), `tuning/lessons.yaml` (lessons being tested), `tuning/prompts/` (the exact prompt each logged clip used) and `examples/` (approved clips).
- **Learning flows up.** The project learns from every logged take; `animegen.py promote` writes `tuning/upstream/UPSTREAM.md`, a proposal of what should move into the baseline.

Besides any `rules/rules.yaml` key, a tuning layer can change wording:
```yaml
tuning:
  block_extra: {faces: "a sentence for the prompt's Keep in mind line (logged fixes land here; the key just names it)"}
  camera: {min_size_jump: 3}
  character_notes: {tilly: "added to Tilly's character lock in every prompt"}
```

## The loop
1. **Build and generate** a clip.
2. **Log it** with a verdict, issues and scores (1-10):
```
animegen.py log shotlist.yaml --take 1 --verdict ok --issue faces-morph --score faces=5 --score weight=8 --score positioning=7 --note "Tilly younger in shot 3"
animegen.py log shotlist.yaml --take 1 --part 3 --shot 2 --verdict rushed --issue rushed      # clip 1, shot 3, beat 2
```
   Scores: faces, bodies, positioning, weight, timing, camera, composition, style, effects. Issues and their fixes: `animegen.py issues` (from `rules/fixes.yaml`). Logging also saves the exact prompt and which wording changes were active, so results can be tied to wording.
3. **Suggest:** `animegen.py suggest` shows score averages (all and last 3), the weakest area, recurring issues and the fixes they call for. Timing needs 3+ samples of a beat type; an issue's fix is suggested once it has come back twice.
4. **Apply:** `animegen.py suggest --apply` writes the fixes into `anime-project.yaml` and adds each as a `testing` lesson in `tuning/lessons.yaml`.
5. **Judge the lesson.** After a few more clips, set it to `confirmed` (scores went up) or `rejected` (remove the tuning). Mark lessons that should hold everywhere `scope: generator`.
6. **Save good clips:** `animegen.py example shotlist.yaml --take 1 --name weight-test-v10` copies the prompt, settings, a small sheet, the clip and its scores into `examples/`. Fill in what worked and what to avoid.
7. **Promote:** `animegen.py promote [--min 8]` writes `tuning/upstream/UPSTREAM.md` (settings that differ from the baseline, wording changes with their scores, confirmed and generator-scope lessons) and copies examples scoring 8+ into `tuning/upstream/examples/`. Apply it to the generator repo: rules into `rules/*.yaml`, lessons into `reference/lessons.md`, examples into `examples/prompts/`. Then mark those lessons `promoted` and remove the matching project tuning, since the baseline now has it.

Change one thing at a time where you can, so a score change has one cause.
