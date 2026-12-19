# Character design: what makes a character recognisable

Model sheets keep a character consistent; design makes them recognisable in the first place. For AI animation this matters twice: a well-designed character survives simplification in wide and fast shots, and a cast that contrasts is harder for the model to blend together.

## Shape language
Build each character on one dominant shape, carried through the body, the costume and the silhouette:
- **Circle:** soft, friendly, safe, young (round faces, round shoulders, soft cloaks).
- **Square:** stable, strong, stubborn, dependable (broad shoulders, blocky armour, wide stance).
- **Triangle:** sharp, dangerous, fast, unstable (pointed hair, angular coats, narrow waists, spikes).
A cast reads best when its shapes contrast: a triangular hero beside a round companion, a square brute against a lean, sharp rival.

## Silhouette
Fill the character in solid black: if you can still tell who it is, the design works. Strong silhouettes come from:
- **Hair:** the single biggest identity marker in anime and manga. Give the lead a hair shape and colour nobody else shares.
- **One unique element:** a hat brim, a long scarf, a weapon, a cape shape, a tail, an oversized coat.
- **Negative space:** gaps between arms and body, cut-outs in armour, a cloak that flares away from the legs.
- **Proportion:** head-to-body ratio and build (a two-head-tall frog next to seven-head-tall humans needs no other label).

## Identity markers (for the generator)
Write each character's markers in the spec's `identity` field: the three or four things that read at any distance. In wide shots and fast action, Kling simplifies faces; the markers are what keep the character recognisable. Example: "a squat yellow frog shape, a brown hooded scarf with trailing ends, a short dagger."

## Eyes and faces
In anime the eyes carry the most expression, so their shape is a personality choice: narrow and heavy-lidded for calm or menace, wide and round for openness or youth, sharp and angled for intensity. Decide it once, put it in the face panel and the `face` description, and say what the eyes are never.

## Colour design
- **One signature colour per main character,** not shared with anyone else in the scene.
- **Contrast between characters** (warm against cool, light against dark) so they separate even when small.
- **A hierarchy:** the most important character or object carries the strongest contrast and the brightest colour.
- **Manga habit:** designs must work in black and white; if a character only reads through colour, strengthen the shapes.

## Design for animation
Simple designs move better and stay on model. Fewer accessories, clear colour blocks, no fine repeating patterns, no details that must stay exactly aligned (like intricate embroidery). What must be complex can live in close-ups (see detail by distance).

## Strong poses (kime)
A held pose has to be worth holding: a clear line of action, a readable silhouette, weight on a definite foot, a clear intent. A weak pose held still is just a freeze; a strong one held still is a statement. Anime is built on holding strong poses and snapping between them.
