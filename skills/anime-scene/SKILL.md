---
name: anime-scene
description: Plan one anime scene for Kling 4.5 as long takes from a numbered reference sheet, with the anime-generator repo: interview, write the scene spec, lint it and build the sheet, storyboard frames and take prompts. Drafts only, never generates.
---

# Anime scene generator (long takes)

The repo does the consistent part: it assembles the sheet and long take prompts from rule blocks, and the linter enforces what we've learned. Your job is the creative part: the interview, the story, the staging, the acting, the physicality, and writing it all into the spec.

`$ROOT` is the repo root (`${CLAUDE_PLUGIN_ROOT}` when installed as a plugin).

## Hard rule
Never submit image or video generation jobs. Read-only Kling calls (who_am_i, element_list, element_get, skill_catalog, query_membership_and_credits) are fine. The person generates everything.

## Read first
`$ROOT/reference/lessons.md` (what real generations taught us), `$ROOT/reference/kling-prompts.md` (the take method), `$ROOT/fundamentals/README.md` and `scene-engagement.md`, plus the craft files a scene needs (staging, acting, fight-choreography, animation-principles). Run `python3 -I $ROOT/generator/animegen.py presets` for preset and device ids.

## The prompt format: `layout: beats`
New scenes use `layout: beats`, modeled on the person's known-good owlbear prompt: the sheet prefix, a panel map by position (the sheet has no numbers), one art-style line, a short direction paragraph of anime grammar (from the style profile), short character locks (`lock:` on each character), then each part as a timed Shot made of sub-beats (1a, 1b...), and a sound line. Each sub-beat is one shot: its framing (`shot:` or `size`/`angle`/`camera`) and one `action:` written vividly, with the physical consequence after a ';' (air on cloth, feet gouging dirt, the defender shoved). The studies are a menu: pick one device per beat on purpose (a quiet close-up before a charge, a cut on the action, a consequence wide), never paste them in as rules. `continues: true` marks a sub-beat that carries on the same shot.

## Writing the fight
Lessons from the plateau review (2026-12-19). The linter checks what it can; the rest is on you.
1. **Every attack is a full sentence of physics:** the strike (`strike:`), its height and line, who it targets, and where the weapon ends up when it misses. A miss can just cut air (at high power the air itself hits the target as a gust); it breaks something only when it actually reaches it. Nothing misses on purpose. Every blow is loaded first (weight back, weapon cocked, then fire), and its speed fits the blow: an instant for quick strikes, a slow, heavy wind-up for a big attack when the scene sets it up. Swings have real momentum: each move starts where the last ended, so combinations follow the swing (a missed forehand carries round into a backhand).
2. **Every device earns its place.** Never take a device because it is on a study's list. Every set piece carries a `why:` tied to this story. Slow-motion "oh shit" moments are a reward the story pays for: one per take unless the take's `earned_slowmo:` says why another is earned.
3. **Stakes land on the person at risk.** A near-miss or a threat goes on whoever the scene is protecting, so the device points at what the scene is about.
4. **Places change only because the action moves them.** A body thrown through a cliff into open sky is a great escalation (Study 01): each new place is simple and bold, and the cut shows how we got there. What doesn't work is a character drifting onto a new background because a pose needed one (leaping on top of a boulder and the plateau changing behind him).
5. **Every place has weather** unless you choose stillness: a mild wind, drifting cloud, mist or rain makes the air visible. For a deliberately still place (a flat empty arena), write `weather: none`.
6. **Gravity always works.** A thrown body arcs and drops, tumbles, bounces and skids; it flies flat only when it's a blur. Never write "flies in a straight line" for anything slower. Keep hits on one scale: the fight climbs in steps, so the biggest blow is bigger than the rest, not from a different film.
7. **Magic hits the physical world.** A dome is driven into the ground, the ground shatters around its rim, dust roils out. Effects touch bodies and terrain; they never float on top.
8. **Every fighter has a style** (`fighting_style:` on the character): pace, weight of blows, how they defend. Write each exchange in both styles (big lumbering swings against fast, jumpy, plentiful strikes) and respect weapon weight: a dagger redirects a sword, it doesn't block it.
9. **Aim like a fighter.** Weapon fighters in anime aim to kill: centre mass or the head. Strikes meant to disable (a disarm, a hamstring) need a reason in the story. The line comes from where the target's centre is: against a small fighter a big one's blows angle down to reach it, and the small one ducks under, slips aside or goes inside.
10. **Power shows in force and what breaks first.** Glowing blades and stylized effects are a choice, not a ban: ask the person, and when they want them, write them into the shots. The scene's `power:` (0-100, default from the style) sets how much the world breaks; at 70+ the linter fails a take where nothing does. Never write words like "grounded" or "realistic" into a high-power scene.
11. **Hits are fast.** A blow landing is a `type: contact` shot of 0.3-0.6 s. Holds go on faces, threat and consequences, not on blows. One action per shot.
12. **Damage scales with power.** At 70+ use `damage: stylized` and give fighters wounds that carry forward.

- **Cut on the action.** When a reaction gets its own beat, it starts while the blow is still moving ("mid-swing, Bog leaps back as the blade passes"), never after it has finished. Otherwise keep the dodge inside the blow's beat.
- **Thrown bodies keep their direction.** They fly away from whoever hit them, on the same screen side in every shot, and the camera never films the flight from across the line.
- **Styles live in the verbs.** Write each fighter's style into every beat (the big one heaves, hacks, lumbers; the small one slips, darts, deflects). Never write "clash", "block" or "trade blows" for a fighter who doesn't meet blows head-on.
- **Props have a grip and stay one shape:** say how each weapon is held (forward or reverse grip) and how long it is.
- **Wounds come from blows we see,** and show on the cloth or skin where the blow landed.
- **The beats fill the clip.** If the beats are shorter than the generation, Kling invents its own shots to fill the rest.

- **The other fighter keeps moving.** In a counter beat, say what the attacker's body is still doing: his swing carries on past, and Bog's dagger meets it on the way. A swing that stops so the counter can land reads as broken (v5's forearm cut).
- **Every hit gets one stylized impact,** sized to the blow: a spray of sparks and grit for a small one, a ring of dust snapping out for a medium one, a ring blasting across the ground with a flash for the big one. That's the "umph" (v5's kick).

Planning is collaborative. The person has their own ideas and knows when one is bad; your job is to draw those ideas out, add options and craft, and build what you agree on together. Never plan a scene alone and present it as done.
- **Ask before proposing.** Before suggesting any beats, ask what the scene is for and what they already picture: the moment they want to see, who wins, what should feel cool, any shot they have in mind, what to test. Offer choices where they help, but leave room for their own answer.
- **Propose options, then narrow.** Offer two or three directions or a few candidate beats, say what each buys, and let them pick, cut and add. Ask about any beat you invented that they didn't ask for.
- **Beat outline first.** Before writing the spec, send the beats in plain words (one line per beat: who does what, the strike, what breaks, why it's there). Build only after they approve it. Catching a bad beat in a paragraph is free; catching it in a clip costs a generation.
- **When a note could mean two things, ask once.** Don't guess and build on the guess.
- **Test small.** Prove a new idea in a 6-8 s test (two characters, one place, one variable) before it goes into a full take.
- **Reviews are strict.** Check frames at full resolution before calling a problem, and score against the studies, not against the last clip.

## Steps
1. **Find the project:** specs live in the person's project folder (with `anime-project.yaml` for defaults and tuning). If there's none, offer `animegen.py new project <name>`. Check settings with `animegen.py tuning <spec>`.
2. **Start the spec:** from an episode stub (`build episode.yaml --stubs`), or `animegen.py new scene <id> --dir <folder>`.
3. **Interview** what isn't settled, in rounds (AskUserQuestion where choices help):
   - Presets (one look; quiet, action and effects direction), exaggeration (subtle, strong, extreme), allowed effects (smears, speed lines, flash frames).
   - Story: genre and audience ("not a children's cartoon" matters for faces), the scene's device in a few words, goal, conflict, hook in the first second, turn, climax, outcome, ending image.
   - Characters: reference images (full body and a face close-up for every main character), age, colours, face in words, physicality (mass, build, how they move, land and get thrown), who they are in action, voice.
   - Format: phone (9:16) or desktop (16:9).
4. **Write the spec:**
   - **Sheet:** character and face panels for everyone; storyboard panels for first frames or individual shots that need exact staging (a shot's `storyboard:` key), with `make:` blocks for any not made yet (static, at most three characters).
   - **Takes:** group parts that must match into one take (up to 45 s including a 3 s sheet handle). Split takes at natural breaks: a new place, a time jump, a total change of angle.
   - **Parts:** job and purpose, register and 2+ devices, context, who is in frame and who enters, positions, first frame with its meaning, wounds gained.
   - **Examples first:** read `$ROOT/examples/prompts/*/example.yaml` and the project's `examples/*/example.yaml`; reuse the shot wording and structure of high-scoring takes with the same preset or kind of scene, and avoid what their `avoid` says.
   - **Characters:** `identity` markers that read at any distance (hair shape, a cloak, a weapon), an `age`, a `face` that says what the face is never (eye size, cuteness), two face panels for main characters when there's an expression sheet (neutral and the key emotion), and props with a size relative to the body.
   - **Set pieces first:** build action from set pieces (`animegen.py setpieces --style <preset>`; rules/setpieces.yaml) and hand-write only the shots no set piece covers. Set `patterns: style` on the scene for the style's FIGHT GRAMMAR (rules/patterns.yaml, rules/style_profiles.yaml). The studies behind them are in `$ROOT/reference/studies/`.
   - **Shots:** `size` and `angle` for every shot (every cut jumps two sizes or moves the camera 45 degrees or more), a `camera` move from rules/camera.yaml (follow, track, ride-in, orbit...), `blocking` for every body (third, depth, facing, distance in body lengths, stance), durations at or above the minimums, hits with all four parts, and reactions that **move someone**. Go heavy on physical detail: what the ground does, what the cloth does, how far bodies travel. Keep movement along the line between the sides; give anyone who must stay put a rule. Describe effects at the size you want them.
   - Quote text containing commas inside `{...}`.
5. **Lint until clean:** `python3 -I $ROOT/generator/animegen.py lint <spec.yaml>`. Fix the spec, never the outputs. Treat warnings as questions.
6. **Build:** `animegen.py build <spec.yaml>` writes `out/plan.md`, `out/storyboard_frames.md` (Flow prompts for missing frames), and per take `sheet.png` (or the command to build it once frames exist), `prompt.txt` and `settings.txt`.
7. **Deliver:** send plan.md, the sheet and the first take's prompt and settings. Make the hardest take first.
8. **Review loop:** when a take comes back, use the `anime-review` skill: it checks the clip against the take manifest, asks a few short questions and logs everything in one command. Recurring problems go into the project first (`suggest --apply`, lessons as `testing`), never straight into the generator. Change one thing per generation where you can.
9. **Hand off to editing** (anime-scene-edit) with the good stretches of each take marked.
