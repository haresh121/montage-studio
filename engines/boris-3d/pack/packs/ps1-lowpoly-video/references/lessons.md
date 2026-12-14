# Lessons: defect checklist + craft notes

These come from building the example film across three versions. Check every contact sheet against the first list.

## Defect checklist (and fixes)

| Symptom on the contact sheet | Cause | Fix |
|---|---|---|
| A huge flat-coloured block fills part of the frame | The camera is inside or right behind a prop (slot cabinet, pillar, table, chair back, a character's head) | Move the camera, or check the line from camera to subject against the prop's bounding box. Remove or move the offending pillar or prop for that shot. |
| We see the back of the hero's head | The camera is on the same side the character faces away from | Characters face +Z by default. For someone seated facing −Z, put the camera at a lower Z (the dealer's side) and hide whatever stands there (`hideHeroDealer`). |
| A floating sign or "FREE!" tag is mirrored | It copied the camera quaternion before the camera moved this frame | Use `userData.bb = true` (the render loop handles it), or rely on the double `update` in `main.js`. |
| Seated extras face away from their table | Chair yaw and character yaw differ by π | Set character `rotation.y` = the direction toward the table (`atan2(dx, dz)`). |
| Someone floats in the air or sinks into the floor | Wrong root Y, or the sit pose used with the wrong hip height | Standing: root y = 0. Seated with `P2.sit()`: root y ≈ 0.02 at the chair's position. |
| The scene is almost black | Lights only near far lamps, or `setLights` not called that frame | Pass an `extra` point light near the subject to `h.light`; raise `amb`. Every shot must call `setLights`/`h.light` every frame, because lights are global. |
| A face is washed out or has a harsh dark jaw | A strong point light too close, or low ambient light in a close-up | Close-ups want an ambient fill of about 0x3a3034 plus one soft key light. Keep point-light colours below about 0xc0. |
| Daylight still shows after the "block out the windows" beat | Window covers default to open | `hallSet` defaults to covered. Pass `windowsOpen: true` only for shots before that beat. |
| A hand covers the face in a close-up | The pose brings the hand to the mouth (drink, cigar) | Reduce the arm angle, or use a separate `armProp` hand coming into frame from below. |
| A prop (lighter, glass) floats without a hand | The prop is placed from maths, not attached | Put it at `wp(hand)` each frame, or add an `armProp`. |
| Sign text is cut off at the frame edge | Placed relative to the head on the wrong screen side | Remember which world axis is screen-left for this camera. Move the sign to the other side, or pull the camera back. |
| Tables overlap in a transform shot | Targets chosen by hand | Generate layouts (e.g. a DFS maze) so they're clean, and animate from a neat grid to the targets. |
| Hair reads as spikes, a bell shape or bars across the face | Hair pieces stick out of the head, or strands hang in front of the face | Keep hair pieces flush with the cap, put front strands slightly behind the face plane, and make bangs lie at about 0.7 rad over the forehead. |
| Frames flicker between shots rendered by different workers | State accumulated across frames (`+=` in update, `Math.random`) | Everything must be computed from `lt`; use `rng(seed)`. |

## Craft notes: what moved the film from "prototype" to "good"

**Edit and staging**
- The narration is the edit. Put cuts about 2 frames before a sentence starts, and land a visual hit on the key noun or verb. A new, varied shot every 1.5-4 s keeps a 90 s short alive.
- Plan shot types like a real editor: an establishing wide, then the medium, the close-up, an insert (hands, objects), POV or top-down, and a reaction. The strongest shots in the example were a top-down maze that forms itself, a POV hand swapping a bill for chips, a close-up of a cigar being lit with smoke, a slumped devastated character, and the final over-the-shoulder shot.
- Visual metaphors beat literal staging: floating "?" sprites, a draining "RISK MGMT" meter, a board flipping from "LOSING" to "EARNING", a loyalty-points counter ticking up, a "-$100,000" pop, a rain cloud over the loser, hearts when someone feels valued.
- Reuse one cast and one or two master sets across the film, so the viewer learns the space. Give the hero a fixed seat (`HERO` in the example) so many shots can cover the same spot from different angles.

**Characters**
- Faces carry the story: change the expression on the word, every shot. A 64×64 pixel face on a sculpted, low-poly head reads well even in medium shots.
- Always layer `P.idle(lt)` under poses. Stiff mannequins kill it. Background extras need tiny loops too (look around, reach for chips).
- Put clothes detail in geometry and texture: lapels, shirt V, tie, cuffs, a fabric noise texture, denim twill, a fur collar made of icosahedrons.

**Light, texture and atmosphere**
- Motivated light: lamps are real point lights (choose the nearest 5-6 to the action). Each lamp gets an additive halo, a light pool on the table and floor, and gold bulbs. Walls get sconces. This matters more than polygon count.
- Blob shadows under characters and furniture ground everything.
- Subdivide floors and walls (about 0.5 m quads) so per-vertex point lights show. A big 2-triangle floor stays flat-lit.
- Canvas textures of 64-128 px: patterned carpet, wood panelling, felt with a real roulette layout, slot screens and scrolling marquees, bottles on the back bar, framed art. Nearest filtering plus mipmaps on large surfaces.
- A cool-to-warm lighting change (`warm` 0→1) is a strong storytelling tool for mood beats.

**Camera**
- Never fully static: slow push-ins on key lines, gentle `handheld`, and orbits for dizziness.
- Whip pans on energetic cuts, and motion blur only where motion is the point (a spinning wheel, flying chips, the "blur" beat). Keep the rest crisp: PS1 jitter is part of the look.
- A quick snap zoom (fov 60→40 over 0.3 s) sells "uh-oh" moments.

**Captions**
- 2-3 words, a thick black outline, the current word in yellow. Place them at the bottom (or middle, if asked) and keep them clear of faces where possible. Size about 56 px caps at 1080p.

**Rendering**
- Render at 960×540 and scale up 2× with nearest-neighbour: crisp PS1 pixels without the blockiness of a 320×240 render.
- Encode at a high bitrate (about 40 Mbps target). Dithered gradients and vertex jitter fall apart at typical YouTube-upload bitrates.
- Parallel workers each take a contiguous frame range, so each builds a shot once. 8-12 workers saturate a desktop GPU.
