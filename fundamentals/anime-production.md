# How TV anime is actually made, and what it means for prompts

AI video drifts toward a generic "anime" average. Real productions follow specific conventions; each one below is now a rule block or check in the generator.

| Production convention | What it means | Where it lives |
|---|---|---|
| **Model sheets** (settei): turnaround, expressions, colour palette, detail callouts | The character and face panels on the sheet are the model; anything that strays is off-model | Sheet panels; FACES; ONE HAND, ONE LINE |
| **Size line-up** (height chart) | Every character's size relative to the others is fixed for the whole production | SIZE LINE-UP; character `height` |
| **Detail by distance** | Wide and fast shots are simplified; close-ups are drawn with the most care | DETAIL BY DISTANCE; close-up face lock |
| **Colour design for each lighting** (day, evening, moonlight) | A character's colours are designed for each light, and shift the same way in every shot | COLOUR UNDER LIGHT; light line |
| **Limited animation and holds** | Spend motion where it matters; in held shots only blinks, breath, hair and mouths move | HOLDS AND SMALL MOTION; RHYTHM |
| **Timing on ones, twos, threes** | Fast action on ones, normal acting on twos, holds for emphasis | MOTION |
| **Mouth flaps** | Mouths move only while the line is spoken and close after it | HOLDS AND SMALL MOTION; VOICE lines |
| **Layout and multiplane pans** | Backgrounds are layered; in a camera move each layer moves at its own speed | CAMERA (multiplane) |
| **Compositing / photography** (satsuei) | Bloom, haze, depth of field and light effects unify cels and backgrounds; each studio has a look | COMPOSITING (per preset) |
| **Impact frames and smears** | A few frames of graphic impact or smear at the exact moment of contact | Scoped `allow` effects |
| **Key poses and anticipation** (genga) | Strong poses at the extremes, held a beat, with readable wind-ups | FORCE AND WEIGHT; RHYTHM |
| **Clean, stable line** | Lines don't wobble between drawings | POSITIVE CONSTRAINTS |
