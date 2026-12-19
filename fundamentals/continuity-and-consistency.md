# Continuity and consistency

Manga artists keep characters "on model" with model sheets and keep scenes coherent by tracking every detail across panels. For AI animation this is the hardest part, because every generation reinterprets the world.

## Staying on model
- **Model sheets:** every character has a turnaround (front, side, back), a face close-up and expressions. These are the source of truth; every keyframe uses them as references.
- **Color bible:** exact plain words for every character's skin, hair, eyes and outfit colors, repeated in every prompt. Plain words hold better than poetic ones ("plain grey steel," not "bronze-grey"; "blue" in metal turns navy).
- **Design simplicity:** simple designs stay consistent; busy designs drift. Fewer accessories, clear color blocks.
- **One style anchor:** a single approved image that defines the look of the whole scene. Every keyframe references it first.

## State tracking
Track per shot, in the spec:
- Positions and screen sides
- What each character holds and in which hand
- Damage, dirt, torn clothing, blood (kept stylized)
- Props on the ground, debris, effects still lingering
- Light (time of day, any effect light)

**Damage persists.** Once a cloak is torn, it stays torn. Once the ground is cracked, it stays cracked.
**Changes happen on screen.** A sword doesn't appear in a hand between cuts; show it being drawn.

## End state = start state
The last frame of shot N is the first frame of shot N+1 in everything except angle and size: same poses, positions, damage and light. This is what makes separate clips read as one continuous event.

## Place and light lines
Write one **place line** (the location in one sentence, with colors) and one **light line** (direction, quality, color, sky) per location. Paste them word for word into every prompt there. Changing wording changes the place.

## AI consistency methods (cheapest and most consistent first)
0. **One take:** shots that must match go in one long take as parts with hard cuts, from one numbered sheet with face panels. A new generation never sees the last pose of the one before, so this beats every method below for continuity.
1. **Chain from the previous clip:** the last good frame of the approved clip becomes the next start frame. Perfect continuity, no image generation.
2. **Crop a master plate:** one wide static image per location with everyone in position; crop it for medium and close shots.
3. **Detail inserts and references:** one-subject close-ups made from crops or from the character's face sheet on the scene's background.
4. **Edit an approved frame:** change a pose or framing with a small edit. Never add a new character this way; it rebuilds the whole image.
5. **Hybrid introduction sheet:** for characters entering, the real start frame as the main panel plus the newcomers in side panels.
6. **Fresh generation:** only for a genuinely new angle or place; it then becomes the master there.

Budget 2-4 generated plates per scene. If one fails twice, simplify it or chain instead.

## Consistency vs. motion
Motion models trade identity for movement: big, fast body twists in close-ups make faces morph. Keep faces in close-ups calm and small in movement; put big motion in wider shots where the face is small.
