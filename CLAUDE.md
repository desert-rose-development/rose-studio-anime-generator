# anime-generator: instructions for Claude

**Start with STATUS.md**: the current state and the lessons from testing. New scenes use `layout: beats`.

This repo plans AI anime at three levels: **season** (character-driven story), **episode** (plot structure), **scene** (takes, parts and shots). Claude writes YAML specs; `generator/animegen.py` lints them and builds the plans, numbered reference sheets and long take prompts.

Scenes use the **long-take method** (reference/kling-prompts.md): each take is one Kling 4.5 generation from a numbered sheet, with hard cuts between its parts and a prompt of up to 32,768 characters assembled from `rules/blocks.yaml`.

## Never
- Submit image or video generation jobs. The person generates everything. Read-only Kling calls are fine.
- Edit built outputs to fix a problem. Fix the spec, a preset or a rule, then rebuild.
- Recreate named copyrighted characters; shows are style references only ("reminiscent of ...").

## Where things are
| Folder | What |
|---|---|
| `fundamentals/` | Story and craft: read before planning (index in its README) |
| `presets/` | Show styles as data: quiet and action registers, signature devices, keyframe and Kling style lines |
| `rules/` | What the linter enforces (rules.yaml, story.yaml) and the text blocks every take prompt is built from (blocks.yaml) |
| `templates/` | Prompt templates the generator fills |
| `schemas/` | Spec templates and the field reference (spec-format.md) |
| `reference/` | Tool knowledge: lessons.md (what real generations taught us), the take method, Kling modes, storyboard frames |
| `generator/` | `animegen.py` (CLI), `takes.py` (scenes), `story.py` (season and episode), `tuning.py`, `stitch.py` (edit assembly) |
| `skills/` | anime-season, anime-episode, anime-scene, anime-scene-edit |
| `examples/` | A sample season, episode 1, the Plateau Ambush scene (old long layout, test fixture) and `weight-test` (the beats format); real stories go in project repos |

## Commands
```
python3 -I generator/animegen.py presets
python3 -I generator/animegen.py new season|episode|scene <id> --dir <folder>
python3 -I generator/animegen.py lint <spec>
python3 -I generator/animegen.py build <spec> [--out DIR] [--stubs]
python3 -I generator/animegen.py numbered-sheet OUT (--panel IMG[@box] | --big IMG[@box]) ...
python3 -I generator/animegen.py last-frame CLIP OUT [--crop]
python3 -I generator/animegen.py contact-sheet CLIP OUT
python3 -I generator/animegen.py tuning <spec>
python3 -I generator/animegen.py log <spec> --take N [--part P --shot S] --verdict rushed|ok|slow|failed [--issue X]
python3 -I generator/animegen.py suggest [--apply]
python3 -I generator/animegen.py issues
python3 -I generator/animegen.py cuts CLIP
python3 -I generator/animegen.py build SPEC --layout cards|topics
python3 -I generator/animegen.py setpieces [--style ID] [--kind KIND] [--show ID]
python3 -I generator/animegen.py patterns [--style ID]
python3 -I generator/animegen.py example <spec> --take N --name NAME
python3 -I generator/animegen.py promote [--min 8]
python3 -I generator/animegen.py new project <name> --dir <folder>
python3 -I tests/test_lint.py
```

## Projects and tuning
Stories live in their own project repos (made with `animegen.py new project <name>`), each with an `anime-project.yaml` for defaults and tuning. The generator finds it by walking up from the spec. Settings layer defaults < project < spec < shot; see TUNING.md. After every reviewed clip, log the result with scores (`animegen.py log`) and periodically run `animegen.py suggest`. The generator is the baseline and the project is the working copy: lessons are tested in the project (`tuning/lessons.yaml`) and promoted here only through `animegen.py promote`. See TUNING.md.

## Learning loop
When a generation fails in a new way, add the fix where it will stick: a block in `rules/blocks.yaml`, a banned word or minimum in `rules/rules.yaml`, wording or a style description in a preset, or a linter check with a test in `tests/test_lint.py`. Then rerun the tests.

## Reviews
The `anime-review` skill reviews every returned clip against `out/take-N/manifest.yaml` and logs scores, set-piece verdicts (worked, weaker, missing, overdone), issues and the person's thoughts.

## Fight vocabulary
`rules/setpieces.yaml` (39 set pieces: sequences of shots with slots), `rules/patterns.yaml` (rules that hold across a fight, added as FIGHT GRAMMAR), `rules/style_profiles.yaml` (each show's rhythm, palette, effects, patterns and favoured set pieces). All come from `reference/studies/` (show and Kling clips broken down shot by shot). Scenes should be built from set pieces; every build records them in `out/take-N/manifest.yaml` so reviews can score each one.
