---
name: "anime-scene-edit"
description: "Plan the edit for an approved AI-generated anime scene: analyze the clip and give a timestamped edit list (cuts, impact frames, hit-stop, ramps, color, sound) in the person's editor."
---

# Anime Scene Edit Plan

Turn an approved AI-generated anime clip (usually from Kling, via the build-kling-scene skill) into a dynamic, anime-feeling final cut by planning precise edits in the person's video editor. Video models give motion; anime punch comes from the edit.

## Inputs
Use what build-kling-scene handed over: the video file, the approved beat sheet, the final prompt and the reference anime profile. If called on its own, ask for the video and which anime it should feel like, then research that anime's editing and fight direction with WebSearch and write a short profile (cut rhythm, impact frames, holds, color, sound and silence).

## Step 1: Quick questions (one AskUserQuestion call)
- Which editor: CapCut (default), DaVinci Resolve, Premiere, other
- Where it's going: TikTok or Shorts (9:16), YouTube (16:9), other
- Target final length
- Music: their own track, editor library, none; narration or captions: yes or no
Skip anything already known.

## Step 2: Analyze the clip
Look before planning:
```bash
ffprobe -v error -show_entries format=duration:stream=r_frame_rate -of compact in.mp4
for t in $(seq 0.1 0.5 15); do ffmpeg -v error -y -ss $t -i in.mp4 -frames:v 1 -vf scale=360:-1 f_$t.png; done
ffmpeg -i in.mp4 -vf "select='gt(scene,0.3)',showinfo" -an -f null - 2>&1 | grep -o 'pts_time:[0-9.]*'
ffmpeg -i in.mp4 -af silencedetect=n=-35dB:d=0.3 -f null - 2>&1 | grep silence_
```
Tile the frames into a contact sheet and read it. Build a timeline map: each shot's start and end, what happens, and its problems (reference-sheet frames at the start, white-outs, flicker cuts, drifted faces, dead frames, beats that run long).

## Step 3: The edit decision list
Give a table, in timeline order: timestamp (in to out), edit, why (which reference-anime trait it serves), and how to do it in their editor in plain terms. Don't claim exact menu labels; describe the tool (e.g. "split the clip at 3.4s", "add a speed curve", "keyframe the position"). In CapCut, avoid tools with a Pro badge so the export has no watermark, or say when a step needs Pro.

Order of work:
1. Clean up: trim the reference-sheet frames at the start, white-outs, flicker cuts and drifted frames.
2. Structure: tighten each shot to its strongest moment; cut on motion; vary rhythm (quick cuts in action, long holds in calm or frozen moments).
3. Timing effects: hit-stop (hold 2-4 frames on each impact), speed ramps (slow into a key pose, fast out), freeze frames for dramatic beats.
4a. Weight pass: go through every hit in the clip and make it heavy.
   - Cut on the impact: the cut lands on the exact frame of contact, never a frame early or late.
   - Hit-stop scaled to the hit: 2 frames for a light blow, 3-4 for a heavy one, 5-6 for the climax.
   - A slight slowdown into the wind-up and a snap back to full speed on contact.
   - Screen shake scaled to the hit's size, decaying over a few frames, and a short zoom punch on the biggest hits.
   - Sound for weight: a low-frequency thump under every impact, a short silence before the biggest hit, and a debris or ring-out tail after it.
   - If a hit has no visible anticipation or reaction in the footage, note it as a regeneration fix; the edit can add punch but not mass that was never animated.
4. Impact effects: 2-3 frame white or inverted impact frames on the biggest hits; short keyframed screen shake (3-6 frames); zoom punch-in on a reveal; smash cut to stillness after the climax.
5. Color and lighting: start from the scene's lighting plan if build-kling-scene passed one.
   - Base grade: one look for the whole clip that fits the reference anime (e.g. soft and pastel, or high-contrast).
   - Match: correct shots whose brightness, color or contrast drifted from the rest.
   - Lighting beats: exposure spikes on impacts, a slow push of the effect's color as a spell builds, draining color during a freeze while keeping key magic colors, a saturation punch at the climax.
   - Glow and bloom over spells and fire, and a light vignette to focus a hero moment, only where the reference anime uses them.
   - Fades to black or white for endings or time jumps.
   - Don't try to add light that should fall on characters (a spell lighting a face) in the edit; if it's missing, note it as a regeneration fix instead.
6. Sound: silence before big hits; sync impacts to the music's beats or drops; layer whooshes and impacts; use J and L cuts so sound leads into the next shot; one music drop at the climax.
7. Text: captions or a title only if asked, in a style that fits the reference anime.
8. Export: resolution and frame rate to match the source (usually 24fps), aspect ratio for the platform; for 9:16, reframe each shot to keep the action centered.

## Restraint rule
Tested anime-clip pipelines found that the motion itself has to carry the impact, and that speed ramps, crossfades and flash frames everywhere make an edit look choppy and cheap. So: get the cut points right first (cut on the impact, hard changes in shot size, bimodal rhythm of 2.3-8 s fight pieces and 0.2-1.5 s inserts, about 2-2.5 s per cut on average). Then add effects only where the footage already has weight, and only on the few biggest hits: at most one flash and one strong shake per 10 seconds, hit-stop on key impacts only. Under the exaggerated (Dandadan-style) preset, effects can be bolder.

## Step 4: Anime editing toolkit (choose per the reference profile)
- Impact frame: 2-3 frames of white, inverted or high-contrast flash on a hit
- Hit-stop: a 2-4 frame hold at the moment of contact
- Speed ramp: slow into a key pose, snap out
- Zoom punch: a quick 105-115% scale-in on a reveal or a shout
- Screen shake: a short keyframed position jitter on impacts
- Smash cut: from chaos straight to silence and stillness
- Hold: let a calm or frozen shot breathe for 1-2 seconds longer than feels comfortable
- Color drain: desaturate the world, keep the magic colors
- Letterbox: thin black bars for one dramatic shot
- Sound gap: drop all audio for a beat before the biggest hit

## Step 5: Optional rough-cut preview
Offer, don't assume: if the person wants to see the plan before editing, build a rough preview in the workspace with ffmpeg (trims, hit-stops, impact frames, simple shake) and send it with SendUserFile. Encode H.264 at -preset veryfast. Say clearly that it's a preview of the plan, not the final edit.

## Deliverable
The edit decision list in the reply as a table, plus a short summary of the three edits that will make the biggest difference. If the person wants to keep or share it, offer to put it in a doc.
## Mature content in post (blood, gore level)
Kling generates at a PG-13 level, so a mature look (a vampire show, gothic horror) is finished in the edit. This is your own footage, so the limit is the platform you publish on, not Kling: check its rules (age restriction, content labels) before adding anything.
- **Recolour a creature's fluid.** Generate creature damage with a dark fluid (ink, ichor), then shift it to red in the editor with a colour key or HSL adjustment on that colour range only. Check skin and red costumes aren't caught by the key.
- **2D blood and gore overlays.** Hand-drawn anime blood splatter packs (sprays, drips, splashes, pools) laid over the hit frame on a screen or normal blend, timed to land on the impact frame; add a decal that stays (a splatter on a wall) on the following shots so it persists.
- **Impact accents.** One or two red or black-and-white impact frames on the hit, a short flash of red over the frame, a hit-stop freeze of 2-3 frames.
- **Wounds through clothes.** Kling tears the outer garment along the cut and shows the layer beneath (the shot's `wound:` field); in post, paint the wound along that tear, add blood off the blade on the impact frame, and let it spread through the cloth over the next shots. plan.md lists each wound with its time.
- **Base layers as overlay surfaces.** A garment with `layer: base` is generated fitted, in one flat matte colour, with no folds or detail, and never comes off. It's a clean surface to track and paint over in post (wounds, blood soaking through, scars, tattoos, costume changes). Pick a colour that appears nowhere else in the scene, so it's easy to select.
- **Vampire shows.** Blood magic, bites (held behind the attacker's head in the generation), ash deaths and bat swarms come from the effects library; deepen them in post with red recolours, glows and drips.
- **Plan it in the spec.** List each addition in the part's `post:` field; plan.md shows them under "Added in post", so the generation and the edit are planned together.
- **Nudity and sexual content stay out of this pipeline.** The generator won't write it, Kling blocks it, and these skills don't plan or composite it.
