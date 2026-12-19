# anime-generator: instructions for Claude

This repo plans AI anime at three levels: **season** (character-driven story), **episode** (plot structure), **scene** (shot structure and engagement). Claude writes YAML specs; `generator/animegen.py` lints them and builds the prompts.

## Never
- Submit image or video generation jobs. The person generates everything. Read-only Kling calls are fine.
- Edit built outputs to fix a problem. Fix the spec, a preset or a rule, then rebuild.
- Recreate named copyrighted characters; shows are style references only ("reminiscent of ...").

## Where things are
| Folder | What |
|---|---|
| `fundamentals/` | Story and craft: read before planning (index in its README) |
| `presets/` | Show styles as data: quiet and action registers, signature devices, keyframe and Kling style lines |
| `rules/` | What the linter enforces: banned words, beat minimums, modes, story structure |
| `templates/` | Prompt templates the generator fills |
| `schemas/` | Spec templates and the field reference (spec-format.md) |
| `reference/` | Tool knowledge: Kling modes, keyframe methods, Kling prompt rules |
| `generator/` | `animegen.py` (CLI), `story.py` (season and episode), `stitch.py` (edit assembly) |
| `skills/` | anime-season, anime-episode, anime-scene, anime-scene-edit |
| `examples/` | A sample season, episode 1, and the Plateau Ambush scene |

## Commands
```
python3 -I generator/animegen.py presets
python3 -I generator/animegen.py new season|episode|scene <id> --dir <folder>
python3 -I generator/animegen.py lint <spec>
python3 -I generator/animegen.py build <spec> [--out DIR] [--stubs]
python3 -I generator/animegen.py intro-sheet OUT --main IMG[@box] --new IMG[@box] ...
python3 -I generator/animegen.py sheet OUT IMG[@box] ...
python3 -I generator/animegen.py last-frame CLIP OUT [--crop]
python3 -I generator/animegen.py contact-sheet CLIP OUT
python3 -I tests/test_lint.py
```

## Learning loop
When a generation fails in a new way, add the fix where it will stick: a banned word or minimum in `rules/rules.yaml`, wording in a preset, a template change, or a linter check with a test in `tests/test_lint.py`. Then rerun the tests.
