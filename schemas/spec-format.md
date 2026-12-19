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

## shots
| Field | Meaning |
|---|---|
| `id`, `title` | Number and name |
| `job`, `purpose` | The shot's one job and the sentence "This shot exists to show ..." (fundamentals/purpose.md) |
| `register`, `devices` | `quiet` or `action`; 2+ signature device ids from that register's direction preset |
| `place`, `mode` | A place id; the Kling mode |
| `size`, `angle`, `lens` | Framing (fundamentals/framing.md); the linter warns when two adjacent shots share size and angle |
| `in_frame`, `enters` | Who is visible in the first frame; who arrives during the shot |
| `start` | How the start frame is made: `method` plus its fields (below) |
| `keyframe` | For `fresh`, `edit`, `crop`, `insert`: `framing`, `dominant`, `staging`, `pose` (per character), `layers`, or `change` for edits. Static positioning only |
| `scene`, `first_frame`, `optics` | Prompt lines |
| `beats` | List of `{dur, type, action, camera}`. Types and minimum seconds are in `rules/rules.yaml`. Hit types (`exchange`, `release`) need `anticipation`, `impact`, `reaction`, `follow_through` |
| `acting` | Per character: posture, weight, intent and reaction through the shot |
| `physics`, `lighting_effects`, `audio` | Prompt lines |
| `state` | Per character damage or condition so far, added to their description |
| `end_state` | Where everything is at the end; the next shot starts here |
| `cut_to_next` | `reason` (cause-effect, match-action, reaction, eyeline, bridge, match-shape, contrast, scene-change) and `why` |
| `final_fade` | Allows silhouette words in this shot only, for a planned final-second fade |
| `status` | Optional: `planned`, `approved`, with `clip` path once generated |

### start methods
| Method | Fields | Meaning |
|---|---|---|
| `chain` | `from_clip` | Last frame of the previous approved clip |
| `crop` | `from`, `box` | Crop of a master plate |
| `insert` | `refs` | A one-subject detail close-up |
| `edit` | `from`, keyframe `change` | A small edit of an approved image |
| `intro-sheet` | `main`, `main_desc`, `newcomers: [{char, image, crop}]` | Hybrid sheet for characters entering |
| `fresh` | `refs` (optional) | New generation; only for a new angle or place |
| `sheet` | `panels`, `panel_map` | Full reference sheet |
| `none` | | Text only (not for 4.5 Preview) |

Paths are relative to the spec file.
