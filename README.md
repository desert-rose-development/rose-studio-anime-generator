# anime-generator

A generator for AI anime: plan a **season**, break it into **episodes**, break those into **scenes**, and build each scene as long Kling 4.5 takes from numbered reference sheets (see reference/kling-prompts.md). Specs are YAML; a linter enforces everything learned so far (banned words, timing, weight on hits, static keyframes, screen sides, story structure), so quality doesn't depend on remembering the rules.

It drafts only: keyframes are made in Google Flow (free) or Kling image, and video in Kling, by you.

## The three generators
| Level | Focus | Spec | Output |
|---|---|---|---|
| **Season** | Characters and the overarching plot: wants, needs, flaws, arcs, theme, plot points, setups and payoffs | `season.yaml` | `season.md`, the season bible |
| **Episode** | Plot structure: cold open, A and B plots, three acts or kishōtenketsu, value shifts, ending hook | `episode.yaml` | `episode.md` plus scene spec stubs |
| **Scene** | Takes, parts and shots: hook, turn, staging, acting, force and physicality, continuity | `spec.yaml` | `plan.md`, a numbered sheet and long prompt per take, storyboard frame prompts |

## Quick start
```
pip install pyyaml pillow        # and ffmpeg for video commands
python3 -I generator/animegen.py build examples/bog-and-tilly/season.yaml
python3 -I generator/animegen.py build examples/bog-and-tilly/episodes/ep01/episode.yaml --stubs
python3 -I tests/test_lint.py
```

## Your stories live in their own repo
```
python3 -I generator/animegen.py new project my-anime --dir ../my-anime
```
A project repo holds seasons, episodes, scenes, character and place art, and `anime-project.yaml` (defaults and tuning). The generator finds it automatically from any spec inside it.

## Tuning
Timing and other settings are tunable per project, spec or shot, and the results log turns your reviewed clips into suggested timings. See [TUNING.md](TUNING.md).

## Using it with Claude
Install it as a plugin (it bundles the skills), or attach the repo to a session; `CLAUDE.md` tells Claude how to work in it. Then ask for a season, an episode or a scene, and Claude interviews you, writes the spec, lints it and builds the prompts.

## Extending
- **Styles included:** Frieren, Jujutsu Kaisen, Dandadan, Mushoku Tensei, Demon Slayer, Mob Psycho 100, and two western series, Castlevania and Avatar: The Last Airbender.
- **New show style:** add `presets/<id>.yaml` with quiet and action registers and at least five signature devices each.
- **New rule:** add it to `rules/rules.yaml` (and a test).
- **New fundamentals:** add a file to `fundamentals/` and list it in its README.
