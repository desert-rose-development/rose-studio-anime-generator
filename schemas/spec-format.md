# File format

Seasons (`season.yaml`) and episodes (`episode.yaml`) are described by their templates in this folder. A scene is a folder with a plan and a shot list; characters and places are profiles shared by every scene. Start them with `animegen.py new scene|character|place ID --dir FOLDER`. Paths are relative to the file they're in.

## Scene plan: `scene.yaml`
`scene_plan:` the story, never printed: `id`, `title`, `purpose` (required), `goal`, `conflict`, `turn`, `outcome`, `hook`, `value_shift` (`from`, `to`), `moments` (labels for planning), `register`, `place`, `characters`, `est_seconds`. Camera, clips, shots and beats belong in the shot list (the linter says so).

## Shot list: `shotlist.yaml`
Shots and beats are king: this is the only thing that reaches Kling.

### `shotlist:`
| Field | Meaning |
|---|---|
| `presets` | A preset id from `presets/` (or roles: `{look, action}`) |
| `format` | `aspect` (16:9, or 9:16 for phones), `device`, `resolution` (480p drafts) |
| `cast` | Character profile ids |
| `place` | A place profile id |
| `sides` | Required: `left` and `right`, who is on which screen side for the whole scene |
| `power` | 0-100, how much the world breaks (default: the style profile's). One short line in the prompt; `guide` turns the rest into notes for the beats |
| `exaggeration` | `subtle`, `strong` or `extreme`; for writing beats (`animegen.py guide`), not printed |
| `allow` | Stylized effects the style permits: `smears`, `speed_lines`, `flash_frames`, `impact_frames`, `silhouettes` (default: the style profile's) |
| `props`, `fight_rules` | Lines printed in the character lock (what's in each hand; who wins how) |
| `keep_in_mind` | Extra lines for the "Keep in mind" line (logged fixes go there automatically) |
| `direction`, `acting_style` | Override the style's direction line; `film` (faces act like real actors) or `broad` |
| `mode` | Kling mode (default `kling-4.5-preview`; see rules/rules.yaml `modes`) |
| `effects_custom` | Your own named effects, for shots' `fx` |
| `tuning` | Settings for this scene only (see TUNING.md) |

### `clips:`
Each clip is one Kling generation from the reference sheet: `id`, optional `title`, `watch` (what to check when it comes back), and `shots:`.

A **shot** is one camera setup, a hard cut from the one before:
| Field | Meaning |
|---|---|
| `camera` | Required: framing, angle, whose shoulder, any move ("Hard cut, low side view, wide lens, tracking the bald mercenary") |
| `size`, `angle` | Optional, from rules/camera.yaml; they let the linter catch weak cuts. `over-shoulder` and `pov` angles need `over:` (a character) |
| `in_frame` | Who is in it (default: the cast); anyone named in its beats must be here |
| `sound` | The sounds, in order; gathered into the prompt's sound line |
| `fx` | Named effects from rules/effects.yaml or `effects_custom` |
| `beats` | The beats under this camera |

A **beat** is one action:
| Field | Meaning |
|---|---|
| `dur` | Seconds; each `type` has a minimum (rules/rules.yaml `beat_minimums`) |
| `action` | Who acts, then the one action; its physical consequence after a ';' (no "then", at most two ';') |
| `type` | `simple` (default), `contact`, `exchange`, `release` (hits), `hold`, `pause`, `insert`, `swap`, `forming` |
| `hit_size` | `small`, `medium` or `big` for hits; a big hit needs its load written in this beat or the one before |
| `effect`, `light` | A line added after the action |
| `flash`, `impact_frame` | `true` for one white flash or black-and-white impact frame (needs `allow`) |
| `voice` | `{who, how, line}`; the speaker must be in the shot |
| `camera` | Only when the camera moves during this beat |
| `blocking` | Not printed; per character, where they are and which way they travel (the linter checks thrown bodies and head-on blocks) |

A shot entry can instead be a **set piece** from rules/setpieces.yaml (`animegen.py setpieces [--style ID]`): `setpiece` (its id), `why` (required: what it does for this story), `slots` (a character key per cast slot, text for the rest), optional `sides`, `variant`, `overrides` (`{2: {dur: 0.8}}`, 1-based) and `in_frame`, `sound`. It expands into one shot per cut, each with its camera.

## Profiles
- `characters/<id>.yaml`: `character:` `name`, `lock` (one or two sentences: size against the others and anything the sheet can't show), `moves_like`, `fighting_style`, `sheet: {full, face}` (an image or a list, each with an optional `crop: [x0, y0, x1, y1]`), plus any planning notes (not printed). `main: false` for minor characters.
- `places/<id>.yaml`: `place:` `line` (the place in one sentence), `light`, `weather` (or `none` for a deliberately still place), `sheet: {image, big}`. The place image is the sheet's picture of the look.

## Builds
`animegen.py build shotlist.yaml` lints, then writes the next `vN/` beside it (one clip: files directly in it; several: `clip-N/`): `sheet.png` (unnumbered; panels are named by position in the prompt), `prompt.txt`, `settings.txt` (mode, the exact duration, aspect), `manifest.yaml` (set pieces with their times, for reviews) and `plan.md`.
