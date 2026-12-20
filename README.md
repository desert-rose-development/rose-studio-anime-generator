# anime-generator

A generator for AI anime: plan a **season**, break it into **episodes**, break those into **scenes**, and build each scene as a **shot list** for Kling 4.5: every clip is one generation from an unnumbered reference sheet, cut into shots that each hold the camera, each made of one-action beats. Files are YAML; a linter enforces everything learned so far (banned words, timing, one action per beat, weight on hits, screen sides, story structure), so quality doesn't depend on remembering the rules.

It drafts only: you generate every clip in Kling yourself.

## The levels
| Level | Focus | File | Output |
|---|---|---|---|
| **Season** | Characters and the overarching plot: wants, needs, flaws, arcs, theme, plot points, setups and payoffs | `season.yaml` | `season.md`, the season bible |
| **Episode** | Plot structure: cold open, A and B plots, three acts or kishōtenketsu, value shifts, ending hook | `episode.yaml` | `episode.md`, plus a folder per scene with `--stubs` |
| **Scene plan** | What the scene does in the story: goal, conflict, turn, outcome, its moments | `scene.yaml` | (feeds the shot list; never printed) |
| **Shot list** | Clips → shots → beats: the camera of every shot, one action per beat | `shotlist.yaml` | `vN/`: `sheet.png`, `prompt.txt`, `settings.txt`, `manifest.yaml`, `plan.md` |

Characters and places are profiles (`characters/<id>.yaml`, `places/<id>.yaml`) shared by every scene: their images make the sheet, and a few lines (lock, moves_like, fighting_style; light and weather) go into the prompt.

## Quick start
```
pip install pyyaml pillow        # for the Python you run; -I ignores user installs. ffmpeg for the video commands
python3 -I generator/animegen.py build examples/bog-and-tilly/season.yaml
python3 -I generator/animegen.py build examples/bog-and-tilly/episodes/ep01/weight-test/shotlist.yaml
python3 -I tests/test_lint.py
```
The example's images are grey placeholders; a real project uses its own art.

## Your stories live in their own repo
```
python3 -I generator/animegen.py new project my-anime --dir ../my-anime
```
A project repo holds seasons, episodes, scenes, the character and place profiles with their art, and `anime-project.yaml` (defaults and tuning). The generator finds it automatically from any file inside it.

## Tuning
Timing and other settings are tunable per project or file, and the results log turns your reviewed clips into suggested timings and fixes. See [TUNING.md](TUNING.md).

## Using it with Claude
Install it as a plugin (it bundles the skills), or attach the repo to a session; `CLAUDE.md` tells Claude how to work in it. Then ask for a season, an episode or a scene, and Claude works it out with you, writes the files, lints them and builds the prompt.

## Extending
- **Styles included:** Frieren, Jujutsu Kaisen, Dandadan, Mushoku Tensei, Demon Slayer, Mob Psycho 100, and two western series, Castlevania and Avatar: The Last Airbender. Avatar, Castlevania, Dandadan and Mob Psycho 100 aren't studied yet.
- **New show style:** add `presets/<id>.yaml` (`reminiscent_of`, an `art_style` line, `acting_style`) and a profile in `rules/style_profiles.yaml` (its direction line, allowed effects, power), ideally from a study in `reference/studies/`.
- **New rule:** add it to `rules/rules.yaml` (and a test).
- **New fundamentals:** add a file to `fundamentals/` and list it in its README.
