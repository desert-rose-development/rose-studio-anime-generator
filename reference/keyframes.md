# Storyboard frames (keyframes)

**In the take method, keyframes become storyboard panels on the numbered sheet.** They set a part's framing, positions, place and light; faces and designs always come from the character and face panels. Everything below still applies to making them: static positioning shots, made cheaply and consistently, at most three characters with one dominant. A storyboard panel's `make:` block in the scene spec produces its Flow prompt automatically (out/storyboard_frames.md). Plain start frames (chaining a clip's last frame, crops) are still useful for one-off shots outside takes.


## Where to make keyframes (the person generates; never generate for them)
- **Google Flow (default).** Image generation in Flow (Nano Banana) is free, so keyframes are made there and only the video uses Kling credits. Flow has no connector; the person runs it in the browser. For each keyframe, list the exact Flow ingredients to add (character images, face close-ups, the place plate, the style anchor), give the prompt, and suggest fixing small problems with Flow's lasso editor instead of regenerating. Characters without reference images get a design image in Flow first (e.g. a lineup of the enemies), named so it can be added as an ingredient later.
- **Kling image generation (paid option).** Uses Kling credits. Its Kling Image 4.0 and O1 models can bind saved Elements for stronger consistency; check them with the read-only element_list and element_get tools. Offer it when Flow can't hold a character's consistency.
- Either way, keyframes use the scene's aspect ratio (9:16 for phone, 16:9 for desktop), downloaded at full resolution, uploaded to Kling as the first frame, and reviewed before use.

## The core rule: keyframes are static positioning shots
A keyframe shows WHERE everyone is and HOW the shot is framed, at a calm instant before the action. The video does the action.
- No swings, impacts, falls, leaps, blades meeting or spells firing in a keyframe. Image models stage contact badly and drift in style when asked for action. Put all of that in the Kling prompt.
- Characters stand, crouch, wait, watch, brace or walk, in clear readable poses with intent (posture, weight, eyeline), never mid-strike.
- At most three characters, with one clearly dominant in the frame. More characters can enter during the clip.
- Say explicitly that nobody looks at the camera, unless the shot is meant to.
- Fix screen sides and keep them in every keyframe.

## Consistency methods (in order of preference: cheapest and most consistent first)
Aim for as few generated keyframes as possible. Each new generation is a chance for the style to drift.
1. **Chain from the previous clip.** If the next shot continues in the same place without a big change of angle, use the last good frame of the previous approved clip as its start frame: `ffmpeg -sseof -0.5 -i clipN.mp4 -frames:v 1 last.png`. No image generation, perfect continuity. Offer to extract it when the person sends the clip.
2. **Crop the master.** Generate one wide, static master plate per location with everyone in position. Make medium and close shots by cropping it (16:9 crop, keep the short side at least 720 px), then, if needed, one light edit in the image tool: "Upscale and sharpen this image; keep everything identical." Same style, same light, same positions.
3. **Detail inserts and references.** Inserts of one body part or object (an eye, a hand on a hilt, a foot sliding on gravel) are the easiest keyframes to make consistently: one subject, simple background, often a crop of an approved keyframe. For face close-ups, start from the character's face reference image with one edit that places it on the scene's background and light.
4. **Edit an approved keyframe** (poses, framing, small changes only; never to add a new character, which changes the whole image: give new characters their own keyframe and a cut). For a new pose in the same place, edit the closest approved keyframe with a short prompt: "Same location, same art style, same lighting and same line quality as this image. Change only: <the static change>. Keep the camera angle and composition." Edits keep the style; fresh generations reinterpret it.
5. **Hybrid introduction sheet** for shots where new characters must enter: the real start image as the main panel plus the newcomers in side panels (see `reference/kling-modes.md`).
6. **Generate fresh only for a genuinely new angle or place** (a reverse angle, a new location). Make it static, and afterwards it becomes the master for crops and edits there.

Generation budget: plan the keyframes as a short list before writing any prompts, showing which method each uses. A typical scene needs 2-4 generated plates; everything else comes from crops, edits, references or chained frames. If a keyframe fails twice, simplify it (fewer characters, less change) or switch it to a chained frame instead of rolling again.

If a keyframe's staging is right but its style drifted, run one cleanup edit with the style anchor as the second reference: "Redraw this image in exactly the art style of the second image: same line weight, same flat cel shading, same colors. Change nothing else."

## Prompt shape for keyframes
- Keep prompts short. Long prompts bury the style instructions.
- Put the style anchor (the first approved keyframe, or the cast's style reference) FIRST in the ingredients, and start the prompt with "Same art style as the first image."
- Separate the character style from the background style: characters in crisp, flat cel shading with smooth even outlines and no texture or watercolor; only the background is softly painted. Otherwise painterly words spread onto the characters.
- Never use words that add streaks or texture: speed lines, motion blur, flying toward the camera, watercolor (for characters), sketch, grain.

## Inputs for every keyframe
Tell the person which images to add as references:
- The character reference images (turnaround or full body, plus a face close-up for main characters).
- The place plate: once a keyframe in a location is approved, a background-only version of it for every later keyframe there.
- The style anchor: the first approved keyframe, included from shot 2 on.
- For a shot that continues the previous one: the previous clip's last good frame.

## Keyframe A template (one per shot, 16:9)
```
16:9 anime keyframe. <shot size, angle>: <who is LEFT / RIGHT>, <pose with line of action, weight and intent>,
<what is flying or breaking>, <foreground / midground / background layers>.
Characters exactly as in the reference images: <name: hair, eyes, skin, outfit with colors>; <name: ...>.
Place: <the one place line, with colors>.
Light: <the one light line>; <light thrown by any effect in this shot>. Faces clearly lit and readable.
Style: <the keyframe style paragraph for this shot's register (quiet or action), word for word>.
No text, lettering, speech bubbles or watermarks; no realistic skin texture, no 3D or CGI look, no film grain.
```

## Posing for body language
- Describe the pose by its line of action, weight and intent, not just the limb positions.
- Pick a calm, readable instant that still shows intent: a ready stance, a coiled crouch, a watchful glance, a braced guard. Never the moment of contact.
- Give the secondary character a pose too: braced, recoiling, reaching, watching with intent.
- Ask for clear readable shapes: limbs clear of the body, hands and weapons visible.

## Keyframe B (end state, only for a move within one shot)
Make it as an edit of A so the background stays identical:
```
Same scene, same lighting and background as the reference. Change only: <camera now tighter / she is now mid-swing>.
```
Never use an end frame across a cut, and avoid a very different end pose in a clip under 5 s.

## Review every keyframe before it is used
Regenerate if any of these is true:
- colors are wrong against the color bible
- a limb is extra or missing
- text was left in
- screen sides are flipped against other shots
- damage from earlier shots is missing
- the pose is neutral or unreadable, or the line of action is unclear
- the style has drifted from the style anchor

## Words that break the look
- "realistic" and "mature" give a 3D-rendered look.
- Color words drift: "bronze-grey" turns copper; any "blue" in a metal description turns navy. Use plain words ("plain grey steel").
- A close-up with no color words can slide toward grayscale; always name colors.
