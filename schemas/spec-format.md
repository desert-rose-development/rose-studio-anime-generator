# Scene spec format

A scene is one YAML file. Claude writes it from the interview; the generator reads it. Start one with `python3 generator/animegen.py new-scene my-scene`.

## scene
| Field | Meaning |
|---|---|
| `id`, `title`, `logline` | Names and a one-sentence summary |
| `format` | `aspect` (16:9 desktop, 9:16 phone), `device`, `resolution` (480p drafts) |
| `presets` | Roles: `look` (exactly one; owns rendering), `quiet`, `action`, `effects`. Ids from `presets/` |
| `effects_note` | When effects come from a different preset: those effects described in the look's rendering |
| `keyframe_tool` | `flow` (free, default) or `kling` (credits) |
| `style_anchor` | The approved image that defines the look; first ingredient of every keyframe |
| `sides` | `left` and `right`: who is on which side for the whole scene |

## places
Each place has a `line` (the location in one sentence with colors) and a `light` (direction, quality, color, sky). Both are pasted word for word into every prompt there.

## characters
| Field | Meaning |
|---|---|
| `name` | As used in beats (the linter checks that anyone named in a beat is in frame) |
| `short` | Name plus 3-5 identifiers with colors, for video prompts |
| `look` | Full visual description, for keyframe prompts |
| `refs` | Reference images to add as keyframe ingredients |
| `element_id` | Saved Kling Element, for Omni-Ref |
| `acting` | `posture`, `moves`, `effort`, `emotion`, `never`, `arc` (see fundamentals/acting-and-body-language.md) |

## sheet
`sheet.panels` is the list of panels, in order. Each take gets its own numbered sheet with only the panels it uses.

| Field | Meaning |
|---|---|
| `kind` | `character`, `face`, `storyboard`, `place`, `prop` or `style` (a frame of the target look; drawing style only) |
| `char` | The character a character or face panel shows |
| `key` | Name for storyboard panels (used by `first_frame.storyboard`) |
| `image`, `crop` | The image (relative to the spec) and an optional crop box `[x0, y0, x1, y1]` |
| `make` | For a storyboard frame not made yet: `register`, `framing`, `in_frame`, `staging`, `pose`, `layers`. Static only |
| `always` | Put this panel on every take's sheet |

## takes
A take is one Kling generation. Its parts are hard cuts inside it.

| Field | Meaning |
|---|---|
| `id`, `title`, `status` | Number, name, and notes on how it went |
| `mode`, `tuning` | Optional per-take mode and tuning (`sheet_handle`, `tail`) |
| `hook` | Overrides the scene hook for this take |
| `parts` | The parts, in order |

### parts
| Field | Meaning |
|---|---|
| `id`, `title` | Number and name (shown as PART n: TITLE) |
| `job`, `purpose` | The part's one job and "This part exists to show ..." |
| `patterns` (scene) | `style` (the style profile's patterns), a list of ids from rules/patterns.yaml, or `none`; adds FIGHT GRAMMAR to the prompt |
| `register`, `devices` | `quiet` or `action`; 2+ signature device ids |
| `place` | Defaults to `scene.place` |
| `context` | One or two sentences: what is happening |
| `in_frame`, `enters` | Who is there from the first frame; who arrives during the part |
| `holding`, `wounds` | What characters carry; damage gained in this part (carried forward into later parts and takes) |
| `positions`, `camera_rule` | Where everyone stands; any special camera rule |
| `first_frame` | `storyboard` (a panel key), `text`, `meaning` |
| `shots` | `{dur, type, label, size, angle, framing, action, camera, blocking}` (sizes, angles and camera moves in rules/camera.yaml; `blocking`: per character, third, depth, facing, distance, stance); hits add `anticipation, impact, reaction, follow_through`; `voice: {who, how, line}`; `flash: true` (needs `allow: [flash_frames]`) |
| `order_of_events` | A strict order, when the part only works one way |
| `lighting`, `sound`, `rules` | Light thrown in this part; the sounds in order; musts and nevers |
| `effects` | true when a spell or effect appears (adds the preset's effect description) |
| `end_state`, `cut_to_next` | Where it ends; the reason for the cut |
| `post` | Things added in the edit, not in the prompt (e.g. "recolour the ink to red blood"); listed in plan.md |

### set pieces (in a part's `shots`)
A shot entry can be a set piece from rules/setpieces.yaml instead of a hand-written shot; it expands into normal shots.

| Field | Meaning |
|---|---|
| `setpiece` | the set piece id (`animegen.py setpieces [--style frieren] [--kind exchange]`) |
| `slots` | its character slots (`cast`, a character key each) and text slots (`weapon`, `colour`...) |
| `sides` | optional screen sides, e.g. `{attacker: right}`; the other characters take the other side |
| `variant` | optional wording variant (default `v1`) |
| `overrides` | optional field changes per shot, 1-based: `{2: {dur: 3}}` |

Each build writes `out/take-N/manifest.yaml`: the set pieces and variants in the take with their times, the patterns used, and how many shots were hand-written. Reviews score each set piece.

## scene (take fields)
`layout` (`topics`, the default, or `cards`: one card per character holding every fact about them once; also `build --layout`), `mode`, `place`, `style_anchor`, `allow` (smears, speed_lines, flash_frames, silhouettes), `exaggeration` (subtle, strong, extreme), `fight_rules`, `props`, `extra_rules`, `music`, `audio`, `blocks` (override any block in `rules/blocks.yaml`).

## characters (take fields)
`age`, `height`, `body` (build and proportions), `outfit` (list of `{garment, material}` from rules/effects.yaml, or `moves`), `colors`, `face`, `physicality`, `who`, `voice` or `silent`, plus `name`, `short`, `look`.

## libraries (rules/effects.yaml)
Scene `damage` (none, light, stylized), `creature_damage` (none, light, stylized, severe) or per creature `creature.level`, `damage_materials`, `particles`; a part's `fx` (effects by key) and `scene.effects_custom` for your own effects.

Paths are relative to the spec file.


## Beats layout (default for new scenes)
`scene.layout: beats` writes the prompt as: sheet opener, panel map by position (unnumbered sheet), art style, direction, character locks (`lock:`), timed Shots of sub-beats, sound. Per sub-beat: `shot:` (free framing line) or `size`/`angle`/`camera`, one `action:` (who acts first; consequences after ';'), optional `effect`, `light`, `flash`, `impact_frame`, `voice`, `continues: true` for a sub-beat that carries on the same shot. Hits: `type: contact`, `strike`, `hit_size`, and one stylized impact in the action.
