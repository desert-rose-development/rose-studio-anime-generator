# Lessons from real generations

The generator baseline: lessons that hold for every project. Projects test new lessons in their own tuning/lessons.yaml and propose them here with `animegen.py promote` (see TUNING.md).

What we've learned from takes we actually ran, and where each lesson now lives (a rule block, a check or a habit). Add to this file after every review that teaches something new.

> **Old method (removed 2026-12-20).** Many lessons below were learned with the long-take method (numbered sheets, storyboard frames, prompt blocks such as FACES or HOLDS) and name where they lived then, in italics. That machinery is gone: scenes are now shot lists (see STATUS.md). The lessons still hold; storyboard frames were dropped because they leaked off-model faces.

## Structure and timing
- **One take beats many clips.** Three shots as one long take from a numbered sheet came out far more consistent and more anime than three separate clips. *(The take method, now the shot list's clips.)*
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

## From the ITOKIRI prompts (second read)
- **Say what kind of film it is.** Their prompts open with genre and audience ("made for adults; not a comedy, not a children's cartoon"). Without it, faces slide toward generic cute anime. *(OVERALL block; scene `genre`, `audience`; checker warns when missing.)*
- **Name the scene's device** in a few words ("the camera gets there before she does") and say what each part exists for. *(Scene `device`; each part's purpose goes into its CONTEXT.)*
- **Take the design only.** From a character reference take the design, not the pose and not the background. *(Sheet block.)*
- **Storyboard frames can drive individual shots,** not just a part's first frame; a shot that names one is framed, staged and lit like it. Kling followed eleven storyboard frames almost shot for shot. *(Shot `storyboard`.)*
- **Acting register:** "the performances of film actors, not cartoon acting; nobody pulls faces" for grounded shows. *(Preset `acting_style`; ACTING block.)*
- **Composition:** the subject is the brightest, sharpest thing; keep open space where the action goes. *(COMPOSITION block; part `composition`.)*
- **Say "no dialogue" when there is none,** or the model may add mumbling. *(DIALOGUE block.)*
- **Variety in repeated things:** stones, sparks and snowflakes differ in size, spacing and direction. *(Constraints.)*
- **Impact frames** are another scoped effect: one two-tone frame exactly on a hit. *(allow: [impact_frames]; shot `impact_frame`.)*
- **Every take note says what to look at.** *(plan.md now lists a review checklist per take, plus the take's own `watch` items.)*

## Content and the prompt budget
- **Kling is PG-13 with zero tolerance for nudity and graphic gore,** and some testers see false positives on swimwear or dramatic scenes. Keep damage stylized (scene `damage`: none, light, stylized), keep everyone fully clothed (BODY FORM), and let the checker flag words that often trip the filter.
- **The prompt budget fills up fast** with five characters and every library on. Above 31,800 characters the generator drops optional blocks in `prompt.drop_order` and says so in plan.md; if too much gets dropped, split the take.

- **Creatures can take damage humans can't.** ITOKIRI's first scene strikes a head off a paper-and-ink demon and ink sprays the room, and it passed on Kling 4.5. It works because the world rule comes first: what the creature is made of, how it tears, and that ink runs out, never blood. *(Character `creature`; CREATURE DAMAGE block.)* It's a pattern, not a guarantee; if a scene keeps getting blocked, tone it down rather than rewording until it slips through.

- **Creature damage has levels too** (none, light, stylized, severe), so a scene can be toned down when Kling blocks it. A mature finish (red blood, overlays) belongs in the edit, planned in each part's `post:` field.

## Audit (prompt read end to end)
- **Read the prompt as Kling will.** An audit found close-up face locks firing on characters who were out of frame or seen from behind, magic text in a take with no magic (from the preset's style lines), and acting rules that contradicted each other. *(Close-up locks use the framing and blocking; effects text is stripped when a take has no `fx`; a line says each character's own acting overrides the show's.)*
- **A style panel beats more style words.** A clean frame from your best take, as `kind: style`, shows the look directly; the words only describe it.

## Manga and character design
- **Identity markers carry characters through simplification.** In wide shots faces are simplified; what keeps a character recognisable is the silhouette and a few markers (hair shape, a cloak, a weapon). *(Character `identity`; IDENTITY AT EVERY DISTANCE block; fundamentals/character-design.md.)*
- **Held poses must be strong poses.** A weak pose held is a freeze; a strong one is a statement. *(HOLDS block.)*
- **Storyboard frames on the sheet are optional.** They lock staging but can leak an off-model version of a character. A take can turn them off (`storyboards: false`); the sheet then lays out larger character and face panels. Test which works better per scene.

## Process
- **Change one thing when you can.** When several change at once, we can't tell which mattered. The second generator test changed style text and prompt length together, and faces got worse; the style text was the likely cause.
- **Log every review** (`animegen.py log`), so tuning learns from real takes.
