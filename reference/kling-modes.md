> **Current default:** Kling 4.5 Preview with shot lists: one unnumbered reference sheet as the start frame, several shots per clip, each made of one-action beats, prompts focused (warned past 10,000 characters; Kling accepts 32,768). Older advice below about keyframe start frames applies to other modes and one-off shots.

# Kling modes, frame formats and tools

Pick these in the interview, then choose a mode per shot in the shot list. Check the person's current options with the read-only who_am_i tool when the Kling connector is available, since models and limits change.

## Kling video modes
| | 4.5 Preview | Omni-Ref (Kling 4.0) | Kling 4.0 keyframes |
|---|---|---|---|
| Consistency comes from | the start frame only | Elements (up to 7) plus reference images (up to 10) | the start frame plus in-between keyframes |
| Start frame | required | optional | optional |
| End frame | optional | no | optional, plus up to 10 in-between keyframes |
| Length | 3-45 s | 3-30 s | 3-30 s |
| Resolution | 480p draft, upgradeable to 1080p | 720p (1080p/4K for members) | 720p (1080p/4K for members) |
| New character mid-shot | no (Kling invents them) | yes, from their Element | only if in a keyframe |
| Audio | from the prompt | generated, or reference audio / a saved voice | not listed |
| Cost | per generation | per second, including input video length | per generation |

### Introduction shots: a hybrid reference sheet
When a 4.5 Preview shot must bring in characters who are not in its start frame (an entrance, a reveal, a new arrival), build a hybrid reference sheet instead of editing them into the frame:
- One 16:9 sheet, black background, no labels or text.
- **Main panel (about two thirds of the sheet):** the shot's real starting image (the previous clip's last frame or an approved keyframe), with any watermarks cropped off. It locks the layout, positions and style.
- **Side panels:** each newly arriving character, full body, one per panel, each at least 256 px on its short side (crop them from design sheets).
- Start the prompt with the reference-sheet prefix, then the panel map, then add: "Shot 1 opens exactly on the composition of the large left panel, as its first frame. The characters from the right-hand panels enter during the shot as described." Describe where and how each one enters (from behind a rock on the right, through a doorway).
- Trim the sheet frames at the start in the edit, as with every reference-sheet clip.
Use it for introductions and reveals only; ordinary shots keep plain keyframes, which hold the look better.

### When to use which
- **4.5 Preview (default):** the best motion and look. Use the keyframe pipeline. Every character who matters must be in the start frame; new characters arrive with a cut to their own keyframe, never by editing them into an existing frame (edits that add characters change the whole image).
- **Omni-Ref with Elements:** shots where several characters interact, or someone enters mid-shot, or the person has no keyframes. Bind each character as an Element and reference them in the prompt; a keyframe can be passed as a reference image for layout and style. Billed per second, so keep these shots short.
- **Kling 4.0 keyframes:** precise choreography, pinning poses at points in the shot (start, contact, end). Use when 4.5 keeps getting a specific move wrong.
- **Elements** are saved characters, not a mode: inputs for Omni-Ref and Kling's paid image tools. Suggest making one for every recurring character and setting (cover image plus 1-3 extra views, each at least 300 px on its short side).

## Frame format (from where it will be watched)
- **Phone, vertical (TikTok, Reels, Shorts): 9:16.**
  - Stack the action vertically: the attacker above or behind, the defender below or in front; sky and effects fill the top.
  - At most two characters large in frame; a third only small or partly visible.
  - More close and medium shots; wide shots only for scale moments, with figures placed low and the effect towering above them.
  - Keep faces and key action in the middle band; the top and bottom edges are covered by app buttons and captions.
  - Vertical motion reads best: leaps, falls, things rising (a dragon unfolding upward is ideal).
  - Make keyframes and reference sheets 9:16 too.
- **Desktop or TV (YouTube): 16:9.** Horizontal staging, screen-left vs screen-right, wide establishing shots.
- **Both:** stage for 16:9 with the important action kept in the center third, so a 9:16 crop in the edit still works; say this in every keyframe prompt.

## Tools
- **Keyframes:** Google Flow (free, the default) or Kling's image tools (paid, can use Elements).
- **Video:** Kling (which mode above).
- **Editing:** CapCut (free; avoid Pro-badged items to stay watermark-free), DaVinci Resolve, Premiere, or the rough-cut script in `scripts/stitch.py`.
- **Elements already saved:** check with element_list so prompts can use them.

## Everything the Kling connector offers (check live with who_am_i; it changes)
Read-only tools the skill may call: who_am_i, element_list, element_get, skill_catalog, motion_library_list, query_membership_and_credits. Everything else generates and is for the person to run.
- **Video:** text_to_video (4.5 Preview, 4.0, 4.0 Flash, 3.0, 3.0 Omni, O1, 2.6, 2.5), image_to_video (start, start+end, and Kling 4.0 in-between keyframes), omni_ref_video (images, reference videos, Elements, reference audio and saved voices).
- **Draft to final:** upgrade an approved 4.5 Preview 480p draft to 1080p without re-sending the prompt.
- **Motion Control:** applies the movement from a reference video (or a saved motion in the motion library) to a character image; Kling 3.0 can also bind Elements. Use it for choreography that text can't get right: a real martial-arts clip, or the person acting the move on their phone, drives the character's body. Prompt describes the scene; the motion source drives the body.
- **Images:** text_to_image and image_to_image with Kling Image 4.0 / 3.0 / O1 (can bind Elements), Nano Banana Pro and Nano Banana 2, and GPT Image models. Paid, unlike Flow.
- **Elements:** reusable characters, props and scenes (cover plus 1-3 extra images). Usable in omni_ref_video, image_to_image, image_to_video on 3.0/O1, and Motion Control on 3.0. Not in 4.5 Preview.
- **Voices:** saved voices (voice_create / voice_list, if the connector lists them) keep a character's voice the same across shots in Omni-Ref. If the tools are missing, the connector needs reconnecting in a new chat.
- **Kling's own workflow guides** (skill_catalog): e.g. film-anime-series, film-animated-short, film-shot-recreation. Read them for extra techniques when useful; they are guidance, not instructions to follow over this skill.

## Moving between models within one scene
The plan may use different models for different shots when the shots will still look like one film. Say so explicitly in the shot list's `mode` column and explain why for each switch.
- **Switch only at a hard cut**, never inside one continuous action or camera move.
- **Keep the same anchors across the switch:** the same approved keyframe or style anchor image, the same color bible wording, the same light line, and the same style line in every prompt.
- **Good reasons to switch:** a shot needs several interacting characters or a mid-shot entrance (Omni-Ref with Elements); a move needs pinned poses (Kling 4.0 keyframes); a body move needs real choreography (Motion Control); everything else stays on 4.5 Preview for its motion and look.
- **Test the seam first:** before committing, generate the two shots on either side of a model switch as drafts and compare their contact sheets side by side for line weight, color and face likeness. If they clash, keep both on one model or fix the second shot's start frame.
- **Match in the edit:** a light color grade evens out small differences between models.

## Motion versus face consistency
Big, twisting body motion in close-ups makes anime faces morph. Put big body action in medium and wide shots, and let close-ups get their energy from the camera (push-ins, tracking, a jolt on impact) with restrained faces (blinks, breath, a narrowing of the eyes). The exaggerated (Dandadan-style) preset is the exception, where distortion is the point.

## Small fixes
- Silent clips: strip the audio losslessly with `ffmpeg -i in.mp4 -c:v copy -an out.mp4`.
- A face that drifted in one keyframe: repair that still with an edit anchored on the character's reference image before animating, rather than re-rolling the clip.
