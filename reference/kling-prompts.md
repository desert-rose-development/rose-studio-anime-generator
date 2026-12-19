# Kling 4.5 shots: frames, timing, prompts and known failures

Block structure and many phrasing rules are adapted from the manga-to-anime skill's tested runs.

## Start and end frames
- **Start only:** single shots and big physical action (strikes, explosions, breath attacks). Kling invents better motion than a forced end frame, which often causes morphing.
- **Start + end (A→B):** camera moves and character moves within one continuous place. A→B timing is unpredictable: clips often hold still and then rush, so always check the contact sheet.
- **Never** use an end frame across a cut or a location change.

## Timing
Kling cuts and paces close to the scripted beat times, so budget by what each shot must show, then add ~1 s of handle and trim in the edit. Keep clips at 8 s or less (colors drift on long clips).

| Shot | Used | Generate |
|---|---|---|
| Establishing / atmosphere | 3-5 s | 5-6 s |
| Reaction / stare-down / dialogue | 2-4 s | 4-5 s |
| Camera-move shot (A→B) | 3-6 s | 5-7 s |
| Hit, impact, insert | 1-2 s | 3-4 s |
| Exchange of blows | 2.5-5 s | 5-6 s |
| Spell or creature forming | 3-5 s | 5-6 s |
| Big release / climax | 4-6 s | 6-8 s |

The edit is bimodal: fight pieces of 2.3-8 s carry most of the time; inserts of 0.2-1.5 s are 3-15% of it. Aim for about 2-2.5 s per cut on average. Chopping everything into 1 s pieces looks choppy.

## Prompt template (one per shot, blocks in this order, under ~1,500 characters)
```
SCENE: <1 line: what this moment is in the story>.
CHARACTERS: <name: hair, eyes, skin, outfit, colors, damage so far>; <name: ...>.
LOCATION MAP: <who is screen-left / screen-right, what is behind them>. Keep these screen positions fixed.
FIRST FRAME: matches the start image: <shot size, angle, composition>.
OPTICS: <lens, e.g. 24mm low angle>, <camera move with speed>, <end framing if an end image is used>.
BEATS: 0-1.5s <...>; 1.5-3s <...>; 3-5s <...>.
ACTING: <each character's posture, weight, intent and reaction through the shot>.
PHYSICS: <weight, momentum, cloth and hair, debris, dust, damage that stays>.
LIGHTING: <the one light line>; <light thrown by effects>; matches the start frame; faces stay readable.
AUDIO: <ambience>; <foley>; <SFX at beat times>; <short line in quotes>. No music.
STYLE: <the Kling STYLE line for this shot's register (quiet or action) from the chosen preset>.
FLOW: <the Kling FLOW line for this shot's register>.
CONSTRAINTS: same faces, hair and outfits as the start frame throughout; characters keep their screen side;
no text, no subtitles, no speech bubbles, no watermarks; no morphing; damage persists; no photorealistic or 3D look,
no slow motion, no white flash frames.
```

**BEATS are the heart of the prompt:**
- 3-4 chained actions per beat, each with a consequence.
- Say where an attack comes from, what takes it, and where it goes.
- Every hit: anticipation, impact, reaction, follow-through.
- Never end a beat on a held pose (except the final shot of the sequence).
- Close each beat with ONE camera sentence (12 words or fewer, starting "The camera"), a different move each beat:
  - "The camera races backward ahead of her."
  - "The camera whips after him and jolts once."
  - "The camera jumps back to a far wide view as the blow lands."
  - "The camera stays close, circling with them."
  - "The camera pushes in fast."

## Phrasing rules
- Positive phrasing beats long negative lists.
- **Don't write** "sakuga", "smears", "speed lines" (white streaks) or "arc" for blades (white crescents). Plain choreography gives the motion, cleaner.
- **No white flash frames.** Use "effects are big, bright and saturated and throw light on everything near them" plus one camera jolt.
- **Contact:** describe hits by their result on clothes, props and the place, not weapons meeting faces. Reads better and passes the safety filter.
- **Dialogue:** `says in a low clear voice, in English: "..."`; 1-2 words. "!" turns it into a shout.
- **Colors:** name skin, hair, outfit and background colors in every prompt.
- **Scale:** size big effects against landmarks ("wingspan wider than the plateau, head above the clouds"); otherwise Kling keeps them small.
- **Silhouettes:** never write "silhouette", "dark", "backlit" or "in shadow" except for a planned final-second fade.

## Known failures and fixes
- Characters static or tiny: no physical verbs, too many wide shots. Give each one an action and keep them large in frame.
- Style drifts glossy, gritty or Western-realistic: banned words, gritty light or setting words ("grim", "overcast", "weathered"), or characters without references. Use the preset's style line, a bright light line, and describe extras in the same simple anime style.
- A creature grows wings or flies: "leaps" or "hangs in midair". Use "rears up" and state "NO wings, never flies".
- Black blob characters: silhouette or darkness words. Remove them.
- White-out frames: an impact flash was asked for. Remove it; flashes go in the edit.
- Rushed, unreadable or skipped beats: the shot is too short for what it must show, or the beat is too thin. Re-budget and add the step-by-step action.
- A→B clip holds still then rushes: use start-only, or give it 5 s or more.
- Characters swap sides: the keyframes disagree. Fix the keyframe.
- Colors drift: clip too long; keep it at 8 s or less and name colors.
- Safety-filter flag: reword contact as its result on clothes, props and the place.
- Kling adds its own cut inside a clip: often usable; check that screen sides survive.
