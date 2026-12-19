# Kling 4.5 takes: the long-take method

This replaced our earlier "one short clip per shot" method after a side-by-side test: the same three shots made as one take, from a numbered sheet, with a long structured prompt, came out far more consistent and more anime. The structure follows the ITOKIRI short (Kling 4.5, prompts written by Claude), adapted and extended with our own rules.

## Why takes
- **A new generation never sees the last pose of the one before.** Shots that must match (positions, wounds, things in hands) go in **one take**, as **parts** with hard cuts between them.
- A take runs up to **45 seconds**, and a prompt up to **32,768 characters**. Detailed prompts are fine; the old 1,500-character advice doesn't apply here.
- Generate long and use what works: a 30-second take may give you 8 great seconds. That's normal.

## The start frame is always a numbered sheet
Kling 4.5 can't combine reference assets with a start frame, so every reference goes on one sheet that **is** the start frame.
- **Character panels:** each character full body (turnarounds work; crop off any text labels).
- **Face panels:** a face close-up for every main character. They lock the face in close shots.
- **Storyboard panels:** frames that set the framing, positions, place and light of a part's first frame. They are **never** a source of faces or designs: say so (the generator does), or characters drift toward the storyboard's version. (Seen in our test: Tilly came out younger and more generic.)
- **Place panels:** an empty establishing view; "take the place only, no figures from it."
- Each take gets its own sheet with only what it needs; numbers follow the panel list. Keep it to about 16 panels.
- **Kling copies what it sees:** name the panels a part doesn't use ("PANELS 4, 5 are NOT used in this part"), or characters appear early.
- **The sheet hold depends on the wording.** With a weak sheet rule our first test held it for about 3 seconds and squeezed the film; with the current block ("show it for only the first 6 frames... do not linger") the second test cut away at 0.25 s and every part landed within a quarter second of its scripted time. Keep a 1-second handle and trim it in the edit.

## Prompt order (the generator assembles it)
1. **Sheet rule:** what the sheet is, how fast to cut away, panels are design reference only, storyboards give staging only.
2. **Faces:** which panels are faces, each face in words, with **age**.
3. **Clock:** total length, each part's start and end, part lengths fixed.
4. **Hook.**
5. **Whole-take rules:** look (preset style line plus a detailed style description), one hand and one line (the colour list), the world, how the fight is staged (numbered), force and weight, physicality, exaggeration, impacts, camera, rhythm and what's allowed (smears, flashes...), motion (on twos and ones), direction and signature devices, who each character is, voices, audio, positive constraints.
6. **Each part:** context, input map, bodies in this part (wounds carried forward), positions, first frame with its meaning, timed shots, order of events (when order matters), lighting lock, sound wave, rules for this part.

## Shots
- Absolute times; each shot: a label (FAST, HELD), **framing** (size, angle, degrees off the line, which third), the action, the camera.
- Never the same framing twice in a row; a close-up is followed by a wider shot.
- **Hits** (exchange, release) need anticipation, impact, reaction and follow-through; the generator adds a three-drawing **hit-stop** after the impact.
- **Blocks never stop dead.** The reaction must move someone: pushed, skidding, thrown, knees buckling, arms slammed back. The linter warns when it doesn't.
- Voices: `VOICE, NAME, how it sounds: "line"`. Each speaking character has a voice profile.

## Force, weight and physicality (always on in action)
Wind-up, commitment through the whole body, hit-stop, blocks that give, knockback with big distances, follow-through, recovery. Plus physicality: each character's mass and build, the ground answering (gravel sprays, grass flattens, dust drifts), the surroundings reacting before the body, secondary motion in cloth and hair, breath, contact pressure, scale. Exaggeration is a setting: subtle, strong (default) or extreme.

## Scoped effects
Smears, speed lines, flash frames and silhouettes aren't banned outright; they're **allowed only where stated**. With `scene.allow`, the generator adds a sentence that limits them to exact moments (a flash only on the frame a blow lands, marked FLASH). Without it, they're forbidden. Our early white-outs came from unscoped flashes.

## Known failures and fixes
- **The sheet stays on screen:** the current sheet block; if it still lingers, raise `sheet_handle` in tuning.
- **Parts squeezed or stretched:** fixed part lengths in the clock and "never shortened" in each part; leave enough duration for the handle.
- **Sparks become fireballs:** the impacts block ("a few small sparks; never an explosion").
- **Faces drift younger or generic, worst in close-ups:** face panels, age in the faces block, storyboards excluded from design, every close-up pointed at the face panel (automatic), and the face description saying what the face is never ("never large, round or doll-like eyes").
- **Geography breaks in a complicated move:** keep moves on the line between the sides; a character who must stay put gets a rule ("Tilly stays at the far left edge").
- **Blocks with no weight:** force rules plus a reaction that moves someone.
- **Characters appear too early:** name unused panels in the input map; say exactly when entrances happen.
- **A wound disappears in the next take:** wounds are carried forward automatically from each part's `wounds`.
- **Style drifts:** the detailed style description, the colour list, the style anchor in storyboard frames.
