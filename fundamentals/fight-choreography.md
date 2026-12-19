# Fight choreography: making many cuts read as one fight

1. **Screen sides are fixed for the whole fight**, and every prompt names them. If a keyframe flips them, regenerate or mirror it.

2. **Every cut has a named reason** (cause to effect, match on action, reaction, eyeline, bridge, match on shape). If you can't name it, change the cut.

3. **End state of shot N = start state of shot N+1:** same poses, damage, positions and props; only angle and size change.

4. **Change shot size hard across a cut.** Adjacent hits never repeat both angle and direction.

5. **Cut on the impact**, or 0-5 frames before it. Never open a piece on a still pose or slow run-up. Hold 0.4-1.4 s only on a result; a clash holds about 1 s at most.

6. **Every hit has a consequence** in the body or the place: a thrown body, cracked ground, a torn cloak, a broken blade. A figure posing inside an effect is not a beat. Choose locations with solid ground and things that can break.

7. **A location change needs a bridge:** a body thrown into the new place, a blast or dust filling the frame, an object leading the camera.

8. **Track state per shot:** weapon in hand, damage, which hand glows, cloak on or torn.

9. **Rhythm:** setup 5 s or less; first hit by about 7 s; a hero close-up every 6-10 s; the stillest shot just before the climax; end on a face, a figure or a result with motion slowing.

10. **Inserts are cheap and make it read as anime:** eyes, a hand tightening on a hilt, a blade meeting a guard, the target's face an instant before. One clip can feed several cuts.
    - Technique chain: wind-up, travel (side view), the target's face, the hit, the aftermath (the longest piece).

11. **Every fighter has a style** that comes from their acting profile: the economical commander wastes no motion; the brawler commits his whole weight; the nervous caster stumbles until she doesn't.

12. **Give the fight a shape:** an opening (who has the advantage), a turn (it flips), an escalation, a climax, and a result. A fight with no turn is a list of hits.

## Checklist
- [ ] Geography established before the first hit.
- [ ] Screen sides written once and repeated in every prompt.
- [ ] Every shot has a cut reason into the next.
- [ ] No two adjacent shots share both size and angle.
- [ ] Every hit has anticipation, impact, reaction and follow-through.
- [ ] Every location change has a bridge.
- [ ] State is tracked per shot.
- [ ] The fight has a turn and escalates.
- [ ] It ends on a face or a result.
