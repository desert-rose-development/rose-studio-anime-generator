# Lessons from real generations

What we've learned from takes we actually ran, and where each lesson now lives (a rule block, a check or a habit). Add to this file after every review that teaches something new.

## Structure and timing
- **One take beats many clips.** Three shots as one long take from a numbered sheet came out far more consistent and more anime than three separate clips. *(The take method; reference/kling-prompts.md.)*
- **Kling follows the clock.** With fixed part lengths in the prompt, every cut landed within a quarter second of its scripted time. Timing is real: give every shot the time it needs. *(Clock block; shot minimums.)*
- **Sheet wording decides how long the sheet shows.** A weak rule held it about 3 s and squeezed the film; "show it for only the first 6 frames... do not linger" cut away at 0.25 s. *(Sheet block; 1 s handle.)*

## Weight and epicness
- **A block written as "catches the blade" stops dead.** Say where the force goes: arms slammed back, skidding a body length, knocked into someone. *(Force block; checker warns when a reaction moves no one.)*
- **A hit-stop sells impact.** Three frozen drawings at contact, then release. *(Added automatically to every hit.)*
- **The place must answer.** Hits feel small when the ground, dust and grass don't react. *(Physicality and epic scale blocks; checker warns when a hit doesn't touch the place.)*
- **Epic comes from scale and contrast,** not effects: stillness before, a low wide-lens camera at the peak, the place changed afterward, landmarks for size, bodies thrown far. *(Epic scale block, on by default.)*
- **Effect words get amplified.** "A burst of orange sparks" became a fireball. Describe small things as small, and forbid what you don't want. *(Impacts block.)*
- **Scoped smears work.** A smear on the fastest swing looked right; unscoped effects caused white-outs before. *(allow: [smears].)*

## Faces and identity
- **Style text must never describe faces.** When preset style descriptions included a generic "simple faces, small noses, clean irises" line, face drift got much worse. Style describes rendering; faces come only from face panels. *(Preset style text fixed; FACES line points at the panels.)*
- **Storyboard frames leak their faces.** Tilly came out younger and more generic when storyboard frames showed a slightly different Tilly. Storyboards give staging only. *(Sheet block; input map.)*
- **Close-ups drift most.** Every close-up now points at the face panel, every part repeats the face lock, and face descriptions say what the face is never (eye size, age, cuteness). *(Automatic close-up lock; FACES IN THIS PART; character `age` and `face`.)*
- **Two face panels beat one:** a neutral face and the key expression (e.g. her fierce face).
- **Detail scales with distance, like real anime.** We copied a rule saying close-ups are "drawn as flat as the wide shots," and it stripped the detail out of Tilly's close-ups, so she came out generic every time. TV anime simplifies faces in wide shots and fast action, and draws close-ups with much more care. The face panels are the close-up target. *(Detail-by-distance block; close-up shots call for full detail from the face panel.)*
- **Small details need saying as drawn marks** ("freckles drawn as small brown dots"), so they survive in mid shots too.
- **Props grow.** Bog's dagger became sword-length. Give props a size relative to the body ("no longer than his forearm, never a sword"). *(Scene `props`.)*

## Choreography
- **Weak cuts look like mistakes.** Cutting from the second mercenary's reveal to the third at a slightly different angle read as a glitch. Every hard cut must jump two shot sizes or move the camera 45 degrees or more. *(Cuts block; the checker errors on a same-angle cut of less than two sizes.)*
- **Positioning is the most awkward part.** Write blocking for every body in every shot: third, depth, facing, distance in body lengths, stance. *(Positioning block; per-shot `blocking`; checker warns when two or more bodies have none.)*
- **A static camera kills action.** Use named moves with speed, path and end: follow, track, lead, ride-in, orbit, crane, push-in, crash-in, pull-out, whip, low-sweep. *(rules/camera.yaml; checker warns on action shots without one.)*
- **Complicated paths break geography.** "Runs wide around Bog" let the attacker get behind him and flipped the sides. Keep movement along the line between the sides, and give anyone who must stay put a rule ("Tilly stays at the far left edge"). *(Part `rules`; reference/kling-prompts.md.)*
- **Kling copies what it sees on the sheet.** Name the panels a part doesn't use, and say exactly when each entrance happens. *(Input map.)*

## Process
- **Change one thing when you can.** When several change at once, we can't tell which mattered. The second generator test changed style text and prompt length together, and faces got worse; the style text was the likely cause.
- **Log every review** (`animegen.py log`), so tuning learns from real takes.
