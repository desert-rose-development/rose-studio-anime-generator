# anime-generator: instructions for Claude

**Start with STATUS.md**: the current state and the lessons from testing.

**Shots and beats are king.** A scene's `shotlist.yaml` (clips → shots → beats; every shot holds its camera, every beat one action) is the only thing that reaches Kling. Planning (season, episode, the scene plan `scene.yaml`) and the character and place profiles (`characters/`, `places/`) feed it.

Planning works at three levels: **season** (character-driven story), **episode** (plot structure), **scene plan** (what the scene does in the story, its moments). Implementation is the **shot list**: each **clip** is one Kling 4.5 generation from an unnumbered reference sheet built from the profiles' images, with hard cuts between its **shots**; each shot holds the camera and its **beats** (one action each). Prompts are focused (warned past 10,000 characters).

## Never
- Submit image or video generation jobs. The person generates everything. Read-only Kling calls are fine.
- Edit built outputs to fix a problem. Fix the shot list, a profile, a preset or a rule, then rebuild.
- Recreate named copyrighted characters; shows are style references only ("reminiscent of ...").

## Where things are
| Folder | What |
|---|---|
| `fundamentals/` | Story and craft: read before planning (index in its README) |
| `presets/` | Show styles as data: what the show is reminiscent of, its art-style line and acting style |
| `rules/` | What the linter enforces and the prompt's fixed sentences (rules.yaml, story.yaml), camera sizes and angles, set pieces, style profiles, the effects library, the issue library (fixes.yaml) |
| `schemas/` | File templates and the field reference (spec-format.md) |
| `reference/` | Tool knowledge: lessons.md (what real generations taught us), Kling modes, and `studies/` (show and Kling clips broken down shot by shot: the menu of devices) |
| `generator/` | `animegen.py` (CLI), `takes.py` (shot lists and the prompt), `story.py` (season and episode), `tuning.py`, `stitch.py` (edit assembly) |
| `skills/` | anime-season, anime-episode (planning: story, scene plans, profiles); anime-scene (the shot list), anime-scene-review (shot by shot, beat by beat, before generating), anime-review (a returned clip), anime-scene-edit |
| `examples/` | `bog-and-tilly/`: a sample season and episode 1, and `weight-test` (a shot list with its profiles; placeholder images; the test fixture). `prompts/` takes what `promote` pushes up. Real stories go in project repos |

## Commands
```
python3 -I generator/animegen.py presets
python3 -I generator/animegen.py new season|episode|scene|character|place <id> --dir <folder>   # scene: a folder with scene.yaml + shotlist.yaml
python3 -I generator/animegen.py guide <shotlist>         # what style, power and exaggeration ask of the beats
python3 -I generator/animegen.py beats <shotlist> [--take N]   # every beat in full, for review
python3 -I generator/animegen.py lint <file>
python3 -I generator/animegen.py build <file> [--out DIR] [--stubs]   # a shot list builds into the next v1, v2... beside it
python3 -I generator/animegen.py numbered-sheet OUT (--panel IMG[@box] | --big IMG[@box]) ... [--no-numbers]
python3 -I generator/animegen.py contact-sheet CLIP OUT
python3 -I generator/animegen.py cuts CLIP
python3 -I generator/animegen.py tuning <file>
python3 -I generator/animegen.py log <shotlist> --take N [--part SHOT --shot BEAT] --verdict rushed|ok|slow|failed [--issue X]
python3 -I generator/animegen.py suggest [--apply]
python3 -I generator/animegen.py issues
python3 -I generator/animegen.py setpieces [--style ID] [--kind KIND] [--show ID]
python3 -I generator/animegen.py example <shotlist> --take N --name NAME
python3 -I generator/animegen.py promote [--min 8]
python3 -I generator/animegen.py new project <name> --dir <folder>
python3 -I tests/test_lint.py
```
The generator needs PyYAML and Pillow (and ffmpeg for `cuts`, `contact-sheet` and `stitch`). `-I` ignores user site-packages, so install them for the Python you run.

## Projects and tuning
Stories live in their own project repos (made with `animegen.py new project <name>`), each with an `anime-project.yaml` for defaults and tuning. The generator finds it by walking up from the file. Settings layer defaults < project < file; see TUNING.md. After every reviewed clip, log the result with scores (`animegen.py log`) and periodically run `animegen.py suggest`. The generator is the baseline and the project is the working copy: lessons are tested in the project (`tuning/lessons.yaml`) and promoted here only through `animegen.py promote`. See TUNING.md.

## Learning loop
When a generation fails in a new way, add the fix where it will stick: a fix in `rules/fixes.yaml` (its sentence goes into the prompt's "Keep in mind" line), a banned word or minimum in `rules/rules.yaml`, a fixed prompt sentence under `beats:` in `rules/rules.yaml`, an art-style line in a preset, or a linter check with a test in `tests/test_lint.py`. Then rerun the tests.

## Reviews
The `anime-review` skill reviews every returned clip against its build's `manifest.yaml` and logs scores, set-piece verdicts (worked, weaker, missing, overdone), issues and the person's thoughts.

## Fight vocabulary
`rules/setpieces.yaml` (42 set pieces: runs of cuts with slots; each expands into one shot per cut), `rules/style_profiles.yaml` (each show's direction line, rhythm, palette, effects, power and favoured set pieces) and `reference/studies/` (the evidence behind both, and the menu of devices for writing beats). Every build records its set pieces in `manifest.yaml` so reviews can score each one.
