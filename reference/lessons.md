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
- **Every panel must be drawn in the target style.** Tilly's face panel is a detailed, textured illustration, while the prompt asks for flat TV cel animation. Kling can't match both, so it redraws her in the generic cel style and loses her freckles and her narrower, older features. Restyle the reference panels into the look first (Flow, with an approved frame as the style anchor), so the panels and the prompt agree. Small details that must survive simplification get written as drawn marks ("freckles drawn as small brown dots"). *(Hypothesis from test 3; checker reminder.)*
- **Props grow.** Bog's dagger became sword-length. Give props a size relative to the body ("no longer than his forearm, never a sword"). *(Scene `props`.)*

## Choreography
- **Complicated paths break geography.** "Runs wide around Bog" let the attacker get behind him and flipped the sides. Keep movement along the line between the sides, and give anyone who must stay put a rule ("Tilly stays at the far left edge"). *(Part `rules`; reference/kling-prompts.md.)*
- **Kling copies what it sees on the sheet.** Name the panels a part doesn't use, and say exactly when each entrance happens. *(Input map.)*

## Process
- **Change one thing when you can.** When several change at once, we can't tell which mattered. The second generator test changed style text and prompt length together, and faces got worse; the style text was the likely cause.
- **Log every review** (`animegen.py log`), so tuning learns from real takes.
