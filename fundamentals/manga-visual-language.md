# Manga and comic visual language, translated

Manga and comics have their own toolkit for showing motion, emotion and impact on a still page. Anime translates each device into motion, camera or edit. For AI video, many of the literal devices break the image, so this file says what to use instead.

| Device on the page | What it does | In anime | In a prompt / in the edit |
|---|---|---|---|
| **Speed lines** | Show motion and direction | Camera tracking, foreground passing, background streaking | Prompt: describe the motion and a traveling camera. Never write "speed lines" (white streaks). Add streaks in the edit if wanted |
| **Focus lines (radiating)** | Force attention on a face or object; shock | Crash zoom or push-in on the face | Prompt: "the camera pushes in fast on her face." Edit: radial blur or zoom |
| **Impact panel / splash** | The biggest moment, often full page | A held hero frame, the biggest framing in the scene | Give it its own shot and more seconds; a hold in the edit |
| **Impact frame (inverted or flat colors)** | A flash of pure impact | 1-4 frames of inverted or two-tone color | Edit only. Never ask the model for flashes |
| **Sound effects (onomatopoeia)** | Sound you can see | Real sound design | Prompt: AUDIO block. Never on-screen text |
| **Emanata** (sweat drops, vein marks, blush lines, stress marks) | Emotion shorthand | Comedic beats in broad styles; real sweat and blush in subtle styles | Prompt: describe the physical behavior ("a bead of sweat runs down his temple") |
| **Shadowed eyes** | Hidden intent, menace, despair | Lighting from above, eyes in shade | Prompt: "the brim of his hood shades his eyes"; don't write "dark face" |
| **Chibi / super-deformed break** | Comedy, deflating tension | A sudden style shift for a beat | Only in exaggerated presets; its own shot |
| **Silent panel** | A beat with no words; let it land | A held shot with ambient sound only | A pause shot: describe stillness and small motion |
| **Beat panel (repeated)** | The same image twice: time passing, awkward silence | A held shot or a repeated cut | A pause shot, or reuse a clip in the edit |
| **Panel border break** | A figure bursts out of the panel: too big to contain | Something bursting toward the lens; frame-filling | Prompt: "lunges toward the camera, filling the frame" |
| **Borderless / bleed panel** | Timelessness, emotion, scale | Long hold, wide framing, slow drift | A pillow or establishing shot with a long hold |
| **Close-up strip of eyes** | Tension; a duel of looks | ECU cross-cuts of eyes | Detail inserts, one per character |
| **Motion multiples** (several limbs) | Show a fast movement path | Smear frames | Never in prompts; it creates extra limbs |
| **Screentone** | Value and texture | Cel shading, gradients | Covered by the preset's style line |
| **Page-turn reveal** | Reveal hidden until the page turns | A hard cut after silence | See pacing-and-rhythm.md |

## Panel layout as storytelling
- **Many small panels:** fast or fragmented time; a flurry. In anime: a burst of short inserts.
- **One big panel after small ones:** the payoff. In anime: the long, wide shot after a burst of short ones.
- **Stacked vertical panels:** a descent, a fall, a power rising. In anime: a tilt or a sequence of shots moving down or up.
- **Diagonal panel borders:** chaos and action. In anime: dutch angles, diagonal compositions.
- **Uniform grid:** calm, measured time. In anime: steady, even cutting.

## Comics vs. manga habits worth borrowing
- **Manga:** decompression (moments stretched across many panels), aspect-to-aspect transitions (mood and place), cinematic page turns, emotional close-ups.
- **Western comics:** dense geography, clear cause and effect, strong silhouette posing, bold value design.
- The best fight sequences take manga's decompression of key moments and comics' clarity of space.
