# Failure Log

Every visual or technical failure found during development goes here, with its **symptom**, **root cause**, **fix**, **where the fix lives**, and **how it is now prevented**. IDs are permanent. Validator codes (`V-*`) link to the entries they enforce.

Legend: [enforced] = prevented automatically (validator/engine default) · [rule] = prevented by a documented rule · [partly] = mitigated only, watch for it

| ID | Title | Area | Status |
|---|---|---|---|
| F-001 | Affine texture "swim" on large polygons | material/geo | [enforced] |
| F-002 | Inconsistent texel density across props | geo/tex | [enforced] |
| F-003 | Non-deterministic frames | engine | [rule] |
| F-004 | Decals / blob shadows vanish (z-fight under vertex snap) | material | [enforced] |
| F-005 | Coloured light muddies saturated props | lighting | [rule] |
| F-006 | Windows invisible behind solid wall plane | assets | [enforced] |
| F-007 | Flat surfaces under lights clip to white | post | [enforced] |
| F-008 | Live screen shows previous state (update order) | engine | [enforced] |
| F-010 | Camera clips into geometry | camera | [enforced] V-CLIP/V-INSIDE/V-UNDER |
| F-011 | Promised subject cropped / off-screen | camera | [enforced] V-CROP/V-OFFSCR |
| F-012 | Subject too small to read at 360p | camera | [enforced] V-TINY |
| F-013 | Subject occluded by foreground geometry | camera | [enforced] V-OCCL |
| F-014 | Subject under Shorts UI (bottom/right) | camera | [enforced] V-SAFE |
| F-015 | Unmotivated whip pans | camera | [enforced] V-WHIP |
| F-016 | Jump cuts | edit | [enforced] V-JUMP |
| F-017 | Shots too short to read | edit | [enforced] V-SHORT |
| F-018 | Frames too dark / blown out | grade | [enforced] V-DARK/V-HOT |
| F-019 | Non-subject foreground dominates frame | camera | [enforced] V-FG |
| F-020 | Floating props | placement | [enforced] V-FLOAT |
| F-021 | Interpenetrating props | placement | [enforced] V-ISECT (bbox, warn) |
| F-022 | Flat black cavity reads as a hole | assets | [rule] |
| F-023 | Side-by-side comparisons don't fit 9:16 | camera | [rule] + V-CROP |
| F-024 | Matcap iridescence is constant on flat surfaces | material | [rule] |
| F-025 | Blob shadows inflate subject bbox (false crops) | validator | [enforced] |
| F-026 | "Draw-order" glitch invisible | demo design | [rule] |
| F-027 | Final render shipped with open QA errors | process | [enforced] render gate |
| F-028 | placeOn while overlapping lands a prop ON another prop | placement | [enforced] V-FLOAT |
| F-029 | Monochrome grade from coloured walls + coloured light | lighting | [rule] |
| F-030 | Music bed dropouts at bar lines (synth) | audio | [enforced] |
| F-031 | Captions desync after shot split/reorder | edit | [rule] |
| F-032 | HUD state and 3D labels disagree | demo logic | [rule] |
| F-033 | Process demo starts empty (no pre-roll) | demo design | [rule] |
| F-034 | InstancedMesh ignored by PS1 shader (stars, chip pins invisible) | material | [enforced] |
| F-035 | Camera targets hard-coded to positions a layout function owns | camera | [rule] |
| F-036 | Whisper mishears script words in captions | pipeline | [enforced] script alignment |
| F-037 | material.clone() severs shared light/fog uniforms | material | [enforced] |
| F-038 | Outlined captions unreadable over bright/busy frames | text | [enforced] caption box |
| F-039 | Visual beats authored on a guessed timeline drift from real VO | edit | [enforced] E.retime(anchors) |
| F-040 | Sky dome clipped by far plane → pale polygon "hole" | camera/env | [rule] |
| F-041 | Traffic/actors drift into the hero object | animation | [rule] + V-OCCL |
| F-042 | Scene init errors wait out a 120 s timeout | tooling | [enforced] fail-fast |
| F-043 | Hair cap covers eyes / fringe misses hairline | characters | [enforced] |
| F-044 | Custom BufferGeometry without normal/uv renders black | material | [rule] |
| F-045 | Standing poses stand the character up out of the chair | characters | [enforced] seated() |
| F-046 | Gag geometry placed in world axes misses the camera | camera | [rule] |
| F-047 | Camera buried in voxel terrain is invisible to V-CLIP | validator | [enforced] voxCam |
| F-048 | POV hands outside a 9:16 frame -> floating phone | camera | [enforced] povRig |
| F-049 | Gag not visible (opaque cabin hides the empty seat) | demo design | [rule] |
| F-050 | v1 copy: topic-syllabus scripts, slow delivery, summary outros | copy | [rule] lint-script |
| F-051 | v1 edit: 4-8 s shots + black dips; dark moody grade | edit/grade | [rule] beats + LOOKS |
| F-052 | Mixed UV projections per triangle smear the face texture on the cheek | characters | [enforced] per-triangle UVs |
| F-053 | Screen overlay 0.5 mm off the body z-fights under vertex snap | geometry | [rule] decal + 2 mm |
| F-054 | Live texture redrawn before beat logic -> stale frame after each cut | engine order | [rule] set.onUpdate |
| F-055 | Pop-in overshoot pushes wide overlay text past the frame edge | overlays | [enforced] bigText auto-fit |
| F-056 | In-world screen text wrapped mid-word | text | [rule] word-wrap reveal |
| F-057 | Scripted edit put an inline // comment before existing code on the same line | tooling | [rule] comments on own line + grep |
| F-058 | Acting reaction makes the opener's first frame a mid-transition pose | acting | [rule] at:-1 on beat 0 + first-frame sheet |
| F-059 | Characters placed per beat float but set-time V-FLOAT never sees them | validator | [enforced] V-FEET / V-SINK |
| F-060 | Walk cycle dropped the hips at passing instead of contact; running hero snapped down a voxel ledge | animation | [enforced] contact drop + flat run |
| F-061 | Pose library: shoulder Y-twist sign flipped, so 'folded arms' swung the forearms outward | poses | [rule] sign convention documented |
| F-062 | Author blindness: after hours of iteration I stopped seeing wrong numbers and hidden subjects | process | [rule] independent reviewer pass |
| F-063 | Flat, rigid hands read as planks / broken forearms | characters | [enforced] relaxed default finger curl |
| F-064 | Unescaped apostrophe broke the compare viewer's whole script | tooling | [enforced] compare.mjs syntax guard |
| F-065 | Character read as a toy next to the reference (sphere head, stripe nose, helmet hair, flat clothes) | characters | [enforced] head.js + clothes.js |

---

## F-001 Affine texture swim on large polygons
- **Symptom:** tile grout and ceiling grids bend into waves near the camera (diner lab, v1).
- **Cause:** the PS1 interpolates UVs linearly in screen space. The error grows with polygon screen size, so big floor quads warp badly.
- **Fix:** (1) every builder subdivides faces with `maxEdge` (default 0.5 m, `engine/core/geo.js`); (2) per-surface `affine` strength: floors, ceilings and walls use 0.35-0.4, props default to 0.7 (`engine/core/material.js`).
- **Prevention:** [enforced] defaults. Never build a floor with `new THREE.PlaneGeometry(w,d)` directly. Use `geo.plane()`.
- **See also:** STYLE_GUIDE §Affine, F-002.

## F-002 Inconsistent texel density
- **Symptom:** one prop's texture looks blurry-huge next to another's fine one, which reads as asset-flip slop.
- **Cause:** default 0..1 UVs stretch one texture over any size face.
- **Fix:** `worldUV(g, mpr)` projects UVs from local position in metres. All `geo.box/plane/wallPlane` use it.
- **Prevention:** [enforced] builders. Target ~64 texels/m (a 64px texture over 1 m, or 32px over 0.5 m).

## F-003 Non-deterministic frames
- **Symptom:** preview and render differ, and QA passes but the render fails.
- **Cause:** `Math.random()` or wall-clock time in scene code.
- **Fix:** `engine/core/prng.js` (`RNG`, `noise`, `fbm`, `poisson`). All animation is a pure function of `t`.
- **Prevention:** [rule] rule: scenes may only read `t`. Grep for `Math.random` and `Date.now` before rendering.

## F-004 Decals / blob shadows vanish
- **Symptom:** blob shadows under tables and chairs are invisible even though the objects exist and are configured correctly.
- **Diagnosis:** forcing `depthTest=false` made them appear, so the depth test was rejecting them.
- **Cause:** vertex snapping moves each triangle's screen position by up to half a pixel. On an oblique floor 2-3 m away that shifts the depth plane by more than the decal's 4 mm lift.
- **Fix:** `geo.decal(material)` applies `polygonOffset(-2,-8)`, and the default lift is 12 mm. `blobShadow` uses it.
- **Prevention:** [enforced] use `geo.decal()` for ANY coplanar overlay (posters, stains, labels on walls, road markings).

## F-005 Coloured light muddies saturated props
- **Symptom:** red chairs came out brown under green fluorescent light.
- **Cause:** a light colour multiplies the albedo, and red × green-tinted light gives brown.
- **Fix:** keep practical light colours near-white with only a slight tint. Put the scene's colour cast into ambient/hemi, fog, and the grade (`gain`/`lift`), which is how reference 1 keeps vivid reds under green light.
- **Prevention:** [rule] STYLE_GUIDE §Lighting: key light saturation < 0.15. Colour identity comes from grade + fog + emissives.

## F-006 Windows invisible behind wall plane
- **Symptom:** window frames rendered, but the "glass" sky was dark.
- **Cause:** the wall was a solid plane in front of the glass.
- **Fix:** `room({ openings: { e: [{x,w,y0,y1}] } })` builds the wall with real holes (`wallWithHoles`). Wainscot height is clamped below the holes.
- **Prevention:** [enforced] use openings for any window or door.

## F-007 Flat surfaces clip to white under lights
- **Symptom:** a tabletop right under a troffer turned pure white and lost its texture.
- **Cause:** Gouraud light sums > 1 plus bloom.
- **Fix:** a highlight shoulder in the composite (`post.shoulder`, default 0.72) rolls highlights off exponentially.
- **Prevention:** [enforced] default on. V-HOT flags frames with more than 25% clipped pixels.

## F-019 Non-subject foreground dominates the frame
- **Symptom:** the diner establishing drift ended with an unrelated tabletop filling the bottom 40% of the frame. It read as a camera operator bumping into furniture.
- **Cause:** the camera path was only authored at its endpoints. The end point landed about 1.5 m from a prop that wasn't the subject, and the subject bbox checks (V-CROP/V-OCCL) can't see that.
- **Fix:** V-FG casts a 9×16 ray grid, attributes each hit to its top-level prop, and warns when a non-subject owns >30% of the frame closer than 2 m.
- **Prevention:** [enforced] V-FG. Deliberate foreground framing (a "dirty" over-the-shoulder shot) must opt in with `allow.foreground` or list the object in `ignoreOccluders`.

## F-008 Live screen shows previous state
- **Symptom:** in B10 the CRT still showed "PRESS START" instead of the final message.
- **Cause:** the engine ran `set.update` (which repaints live screens) BEFORE the video's `hooks.update` (which picks what the screen shows), so the screen always lagged one state behind.
- **Fix:** `engine.renderAt` now calls `hooks.update` first, then `set.update`.
- **Prevention:** [enforced] engine order. Rule: hooks decide state, sets render state.

## F-022 Flat black cavity reads as a hole
- **Symptom:** the TV stand's open front (a flat 0x0a0806 box) read as a missing-geometry hole and dominated the frame.
- **Fix:** model real detail: doors, panels, pulls, reveal gaps. Never use flat near-black to fake depth on a hero-visible surface.
- **Prevention:** [rule] STYLE_GUIDE §Assets.

## F-023 Side-by-side comparisons don't fit 9:16
- **Symptom:** "float vs integer" teapots were placed left/right and cropped. B3c (phone vs RAM) had the same problem.
- **Cause:** at 45° vertical FOV a 9:16 frame is only ~26° wide. At 2-3 m that's under 1.2 m of width.
- **Fix:** stack comparisons in DEPTH (near/far) or shoot along the axis of separation, so the pair reads top/bottom on screen. Label with projected `callout()`s, not fixed screen positions.
- **Prevention:** [rule] CINEMATOGRAPHY §Portrait framing. V-CROP catches violations.

## F-024 Matcap iridescence is constant on flat surfaces
- **Symptom:** the CD data side rendered pure white.
- **Cause:** matcap UVs come from the view-space normal. A flat disc has one normal, so it samples one texel, and additive env plus spec saturates.
- **Fix:** paint the iridescence into the albedo map (angular sectors); the spin supplies the shimmer. Keep `env` for curved surfaces only.

## F-025 Blob shadows inflate subject bbox
- **Symptom:** validator reported teapots and consoles "68% in frame" when they visibly fit.
- **Cause:** `Box3.setFromObject` included blob-shadow decals, which are wider than the object.
- **Fix:** `solidBox()` excludes `noCollide`/`blob_shadow`/wires. Used for all subject tests.

## F-026 Draw-order glitch invisible
- **Symptom:** the "sort error" (far end-wall drawn last without depth test) showed nothing.
- **Cause:** the far object must overlap a NEARER object in screen space for wrong order to be visible, and the end wall was also fully fogged.
- **Fix:** a partition with a doorway, with lit crates hidden behind its solid sections. On error frames the crates draw last with `depthTest=false` and punch through the wall.
- **Prevention:** [rule] demo design rule: a visual that proves X must be checked for "would the frame differ if X weren't happening?"

## F-027 Final render shipped with open QA errors
- **Symptom:** a 4K render went out with a B4 V-CROP error after a late FOV tweak.
- **Fix:** `render.mjs video` runs the validator first and aborts on any error unless `--force`.

## F-028 placeOn while overlapping
- **Symptom:** V-FLOAT reported comparison teapots "floating 0.45 m / 0.89 m".
- **Cause:** they were placed at x=0, z=0 (on top of the hero teapot) and moved in Z afterwards, so the downward raycast hit the hero teapot.
- **Fix:** always `placeOn(obj, x, z, { surfaces: [ground] })` at the FINAL position, restricting surfaces when stacking isn't intended.

## F-029 Monochrome grade
- **Symptom:** the bedroom rendered entirely blue.
- **Cause:** blue wallpaper × blue moonlight × blue ambient × blue TV light.
- **Fix:** neutral or warm surfaces. One cool key (the CRT) against one warm practical (desk lamp). Colour contrast comes from opposing light temperatures.
- **Prevention:** [rule] STYLE_GUIDE §Lighting "two-temperature rule". See also F-005.

## F-030 Music bed dropouts (synth)
- **Symptom:** the spectrogram showed energy holes at every bar line, and the waveform dipped at chord changes.
- **Cause:** per-bar bass envelopes and linear pad crossfades.
- **Fix:** one continuous gliding bass oscillator and equal-power (sine) crossfades. Verified visually with `showspectrumpic`, since audio can't be auditioned.

## F-031 Captions desync after a shot split / reorder
- **Symptom:** after splitting C8 into cache + memory shots, "Memory is far away" played over the cache and vice versa.
- **Cause:** captions are authored on absolute time, and the shots were defined in the opposite order to the narration.
- **Fix:** reorder shots to follow the narration. **Rule:** whenever shots are split or reordered, re-render `stills mid` and read each caption against its image.
- **Prevention:** [rule] (planned: caption entries carry `shot:` and QA warns on mismatch).

## F-032 HUD state and 3D labels disagree
- **Symptom:** the AND demo HUD said "A 1" while the gate labelled A showed a red (off) LED.
- **Cause:** the HUD read `state[i]` by gate index, but the callouts were hand-labelled in the opposite order.
- **Fix/Rule:** [rule] labels, HUD and animation must all derive from the SAME index or data. Never hand-assign a label that duplicates a mapping. Frame strips must be checked for logical consistency, not just looks.

## F-033 Process demo starts empty
- **Symptom:** the "fetch" shot showed an empty conveyor. The first crate reached DECODE after 8 s.
- **Fix:** pre-roll simulations (`fac.update(t - t0 + 8)`) so steady-state is on screen from frame 1.
- **Rule:** [rule] any looping process (belts, flows, particles) starts mid-cycle unless the start IS the story.

## F-034 InstancedMesh ignored by the PS1 shader
- **Symptom:** the starfield in the LLM "embedding space" was missing, and chip pins in videos 1-2 never rendered (nobody noticed, since the chips still looked plausible).
- **Cause:** the custom vertex shader never applied `instanceMatrix`, so every instance collapsed onto the origin inside the chip body.
- **Fix:** `#ifdef USE_INSTANCING lp = instanceMatrix * lp` (and normals) in `material.js`. Videos 1-2 re-rendered.
- **Lesson:** "looks plausible" ≠ correct. Verify every asset feature at least once in isolation (debug camera).

## F-035 Hard-coded camera targets for procedurally placed objects
- **Symptom:** after re-laying out word clusters, the L3 shot ended on empty space (V-OFFSCR).
- **Fix/Rule:** derive shot paths from the object's world position (`getWorldPosition`) or pass the Object3D as `look`.

## F-036 Whisper mishears script words
- **Symptom:** "Now we build it on Pertus", "Silent Hill hit its…", "1,995".
- **Fix:** `videos/<slug>/vo.txt` holds the exact script. `ingest-vo` aligns it to whisper's timed words (Needleman-Wunsch) and interpolates unmatched words. Captions show the script with whisper timing (142/142 matched on video 1).

## F-037 material.clone() severs shared uniforms
- **Symptom:** found by probe: `clonedLed.uniforms.uFogColor !== G.uFogColor`. Every cloned material (per-panel flashes, gates, crates) kept the lights and fog from clone time.
- **Fix:** `ps1()` materials override `clone()` to re-link every global uniform in `G`.
- **Rule:** never deep-clone uniforms for PS1 materials. Use `mat.clone()` (patched) or build a new `ps1({...})`.

## F-038 Captions unreadable over bright frames
- **Symptom:** the LLM "layers" shot had white-lit grid floors behind the caption, and the 1 px outline disappeared into them.
- **Fix:** `drawCaptions` draws a solid black subtitle box (PS1-era style) by default (`box:false` to disable).

## F-039 Beats timed on a guessed timeline
- **Symptom:** visuals were designed on hand-typed caption times. Real TTS runs 45-60 s, and fixed times (gate opens at 3 s, truth table every 2.5 s) no longer land on the words.
- **Fix:** `E.retime([anchor phrases])` sets every shot's start to the moment the VO says its anchor. In-shot events use `E.at('phrase') - shot.t0` or fractions of the shot's duration, never absolute seconds.
- **Rule:** [rule] write the VO script first, anchor every shot to a phrase, and derive all in-shot timings from the VO.

## F-040 Sky dome clipped by the far plane
- **Symptom:** a huge pale hexagon hung over the GTA skyline. I first misdiagnosed it as affine warp; setting `affine:0` changed nothing.
- **Cause:** dome radius 800 plus the camera 150 m off-centre is more than the set's `far` of 900, so the far side of the dome was clipped. The flat background colour showed through a polygonal hole.
- **Fix/Rule:** `set.far > domeRadius + max |camera - dome centre|`, and keep domes `affine:0` with ≥32 segments. Lesson: verify a hypothesis by the fix changing the frame. When it doesn't, the diagnosis was wrong.

## F-041 Actors drift into the hero
- **Symptom:** same-lane traffic crept toward the player car (`offset + lt*1.5`) and eventually overlapped it (caught as V-OCCL "occluded by car_cabin").
- **Rule:** relative-motion actors must move AWAY from, or keep a constant gap to, the hero. Check sign conventions on every relative offset.


## F-042 Scene init errors waited out the full timeout
- **Symptom:** a typo in `people.js` (assigning to a read-only `position`) made every render hang for 120 s before a generic "Waiting failed" error.
- **Fix:** `render.mjs open()` polls READY and aborts immediately on the first `pageerror`, printing the real message.

## F-043 Hair covers the eyes / the fringe doesn't meet the hairline
- **Symptom:** the first character pass had a hair-cap hemisphere down to the eyebrows, which read as a helmet, and the fringe block floated off the forehead.
- **Fix:** the cap's `thetaLength` is solved so the cap ends above the brows. The hairline, sideburns and fringe are painted INTO the face texture so they always meet, and the back-of-head UVs sample hair colour. A nape piece fills the back silhouette (sphere phi-range gotcha: phi π/2 = +Z front, 3π/2 = back).

## F-044 Custom geometry without normal/uv
- **Symptom:** the snap-demo triangle rendered solid black.
- **Cause:** the PS1 shader reads `normal` and `uv` attributes, and a hand-built BufferGeometry had only `position`.
- **Rule:** every custom geometry sets `normal` and `uv` (dummy values are fine for unlit materials).

## F-045 Standing poses stand the character up out of the chair
- **Fix:** `seated(pose)` keeps the pose's upper body and forces the sit legs/hip drop. Use it for every seated beat.

## F-046 Gag geometry placed in world axes
- **Symptom:** the "wall pops through his face" slab was invisible (its projected x was 2.4 NDC, off-screen) because its offset was chosen in world axes while the camera looked diagonally.
- **Fix/Rule:** build gag geometry in CAMERA space (camera right/forward vectors from `E.cam.quaternion`), starting from the element that must be seen (the wall EDGE on the face), and verify with a projection probe before rendering.

## F-047 Camera inside voxel terrain
- **Symptom:** a Minecraft MS camera sat inside a stone hill, so the whole frame was one grey block. V-CLIP didn't fire because voxel chunks are shell geometry.
- **Fix:** `voxCam()` (v2_minecraft) tries azimuths until the camera cell and its neighbours are AIR and the sightline to the head is clear. It throws if none is found.

## F-048 POV hands outside the frame
- **Symptom:** POV phone shots showed a phone floating in space. The arm spread (±0.2 m) put the hands outside a 9:16 frame.
- **Fix:** when holding, `povRig` moves the arms to ±0.075 m, raises them 0.2 m, and rolls them inward. **Residual (fixed in v2.1):** thumbs sat behind the handset. `povRig` now attaches two thumbs to the held object's front face, curled over its lower side edges, in the object's own space. Whatever the arm geometry does, they always read on top of the phone.

## F-049 The gag isn't visible
- **Symptom:** "cars with nobody in the driver's seat" showed an opaque car, so you couldn't see that nobody was driving.
- **Fix:** a see-through cabin with an empty seat and steering wheel, a window-tight frame on the seat, and a big "NO DRIVER" overlay. Rule (with F-026): every claim needs a frame that would look different if the claim were false.

## F-050 v1 copy failures (bad example)
- Topic syllabus instead of one story, 2.4-2.7 words/s delivery, spec lists, and summary outros. See `docs/COPYWRITING.md` §5 for a line-by-line diagnosis.
- **Prevention:** `tools/lint-script.mjs` gate + TTS at 1.2x. v2 measured 3.23-3.61 words/s (reference median 3.44).

## F-051 v1 edit/grade failures (bad example)
- 4-8 s shots, black dips on every cut, fades in and out, dark vignette-heavy "horror" grade, and big boxed VT323 captions.
- **Prevention:** `E.beats()` (VO-anchored hard cuts), `LOOKS.*` presets, `captionsShort`. See `docs/VISUAL_STANDARD.md`.

## F-052 Face texture smeared across the cheek at 3/4 angles
- **Symptom:** in MCU/ECU shots from 30°+ off-axis, the hero's cheek showed blocky brown and skin stripes, like dirt or a bruise (v2_scifi "that was science", "you just didn't notice").
- **Cause:** the head is an indexed sphere. Front vertices used the planar face projection and back vertices used the corner texel. Triangles straddling the side had mixed UVs, so the interpolation swept the whole 64×64 face texture (hairline, brows, eyes) across a thin band on the cheek. The painted hard-edged side shading (6 px bands plus temple blocks) added more dark patches.
- **Fix:** `toNonIndexed()` plus per-triangle UV assignment, so a triangle is either all planar or all back texel. Side shading is now 4 px and soft (Gouraud already darkens the sides), and side hair is 7 px wide and ends above the ear.
- **Rule:** never mix UV projections across the vertices of one triangle. Split the geometry at the seam. Check every character asset from 0°, 45°, 90° and 180° before use.
- **Follow-up (same night, caught in the final ECU):** the first fix gave the whole back hemisphere the hair texel, so a hard brown band ran from the temple down to the jaw behind the ear. Back triangles now use the hair texel above ear level (avg y ≥ 0.10) and a soft-skin texel below it (long hair excepted). I verified it on the scifi ECU, a from-behind CPU shot and the PS1 over-the-shoulder shot. Lesson: verify a fix in the *final master* at the angle that exposed it, not only in a mid-beat still.

## F-053 Screen decal z-fights the bezel under vertex snap
- **Symptom:** the Android handset screen looked "torn": a diagonal bite out of its top-left corner that changed as the camera moved (v2_phones "first android phone").
- **Cause:** the screen plane sat 0.5 mm (scaled) in front of the body face. The clip-space vertex snap moves vertices by up to half a snap cell in depth-affecting ways, so part of the screen fell behind the body.
- **Fix:** 3 mm gap plus `geo.decal()` polygon offset on the screen material.
- **Rule:** any coplanar-ish overlay (screen, label, sticker) gets ≥ 2 mm clearance at real scale **and** `decal()`. The blob-shadow rule (F-003) applies to every overlay, not just floors.

## F-054 One-frame stale texture at every cut
- **Symptom:** the first frame after a cut showed the previous beat's phone UI / scope trace. A stills render at mid-beat even showed the wrong screen entirely (the "no app store" beat showed the Messages screen).
- **Cause:** the live texture was redrawn in the video's `update()`, which runs **before** the beat's `do()` sets the state (order: hooks.update → beat.do → set.update).
- **Fix:** redraw state-driven textures in `set.onUpdate(...)`, which runs after the beat logic (v2_phones slabUI, v2_scope tube).
- **Rule:** `update()` resets state; `do()` sets state; `set.onUpdate()` consumes state.

## F-055 Overlay text clipped by the frame edge during its pop-in
- **Symptom:** wide overlays ("WHO SAT? THE CAT", "EVERYTHING ELSE: ON DISC") lost their first/last letters for the first few frames.
- **Cause:** `bigText` pops in with a 1.15x overshoot. A string that fits at 1.0x overflows at 1.15x.
- **Fix:** `bigText` auto-fits the font size so `(width + outline) × PEAK` fits within 96% of the space to the nearer frame edge, where PEAK = 0.6 + 0.55/sin(0.75π) ≈ 1.38.
- **First attempt was wrong (caught in the final review strip):** I used 1.15, which is the scale at the *end* of the pop, not its mid-animation peak. Stills at mid-beat looked fine, but the finals still clipped on the pop-in frames. Verified at the actual peak frame after the correction.
- **Rule:** when fitting to an animated value, compute its true maximum over the animation, not its endpoint.
- **Rule:** the validator can't see 2D overlays, so check every overlay on its **first** frames in the review strip, not just at mid-beat.

## F-056 Screen text wrapped mid-word
- **Symptom:** the chatbot screen read "the cat sat o / n the". Lines were cut at a fixed 15 characters.
- **Fix:** wrap the full string on word boundaries first, then reveal N characters across those lines, so words never break or jump lines while typing (`wrap()` in v2_llm).

## F-057 Inline `//` comment swallowed the rest of a scripted edit's line
- **Symptom:** after a scripted edit, the v2_scope tube set lost its night look, ambient and glass opacity, and the v2_cpu chip city lost its ambient and sky colour. The scene still loaded without errors, so nothing flagged it.
- **Cause:** the edit appended `...; // comment` in the MIDDLE of a one-line statement chain. Everything after `//` on that line became a comment.
- **Fix:** comments moved to their own lines, settings restored, both videos re-rendered.
- **Rule:** scripted edits put comments on their **own line**, never inline before existing code. After any scripted edit, run `grep -n "//[^'\"]*;.*(set(\|= )"` over the scenes to catch swallowed statements.
- **Recurrence (same night, by me):** minutes after writing this rule I did it again in v2_scope (`knob.scale.setScalar(1.6); // enlarged…` swallowed the `sc`/`sL` definitions). This time the scene threw on load, so it was caught immediately. The first occurrence failed **silently**, which is the dangerous case. Care alone clearly isn't enough, so `render.mjs` now runs `swallowLint()` on the scene and `v2kit.js` before every stills/qa/video run and exits 1 unless `--force`. It was tested against the exact buggy line (caught, exit 1) and all 8 current scenes (0 false positives).

## F-058 Opening frame caught mid-reaction
- **Symptom:** the scope video's first frame (the one a scrolling viewer sees before deciding to stay) showed the hero with an arm flailing between poses.
- **Cause:** `act()` starts each reaction 0.04-0.12 s into the beat. Mid-video that reads as life on the cut, but on the opening beat it makes frame 1 a transition pose. It came in with tonight's acting pass and was found by a dedicated first-frame sheet of all 8 masters.
- **Fix:** opening beats pass `at: -1` (settled from frame 0) in PS1, CPU, LLM and scope. Verified at 0.15 s and 0.5 s (identical, clean pose).
- **Rule:** the opener's first frame is its thumbnail. After any change that touches beat 0, check a still at 0.1-0.2 s and include `out/_COMPARE/_hooks/first_frames.png` in review.

## F-059 Characters floating, invisible to the validator
- **Symptom:** in v2_gta's ending, the hero and his clone stood at y = 0.15 on bare ground (the state set has no sidewalk mesh), floating 15 cm. QA passed.
- **Cause:** V-FLOAT is a build-time check on registered props (`S.prop`). Characters are added with `S.add` and positioned per beat inside `do()`, so no check ever sees their final placement.
- **Fix (content):** grounded at y = 0.
- **Fix (engine, built):** V-FEET in `validateSample()` raycasts down from each visible character's ankles every QA sample. It warns above 6 cm and errors above 12 cm (body scale, so the 0.1-scale CPU hero works), skips lying poses, and `allow.float` exempts airborne beats. V-SINK warns when feet sink more than 10 cm.
- **First version was wrong:** rays started AT the ankle, so a foot sunk a few mm into a floor started below the surface, missed it, and reported "over nothing". Seated office heroes in 3 videos false-alarmed. Rays now start 0.3 m above the ankle.
- **Rule:** any object placed inside a beat's `do()` needs a per-frame check, not a set-time one.

## F-060 Floaty walk cycle + ledge snap (found by V-FEET)
- **Symptom:** every walking character hovered 7-25 cm at each footfall (Minecraft hero, LLM reader, CPU hero). In Minecraft's running beat, the hero stood on a ledge edge and then dropped 1 m in one frame.
- **Cause (walk):** `walkPose` applied its hip drop at PASSING (|cos| = 1). But with the legs spread at CONTACT, straight legs are shorter vertically by legLen·(1 − cos stride), so both feet lifted.
- **Cause (ledge):** `place()` snaps y to the voxel column under the root, so crossing a 1-block step teleports the character.
- **Fix:** drop = −0.88·(1 − cos(s·A)) (the planted foot stays on the ground), stride trimmed to 0.47-0.6 rad, and the running beat moved to the first 6-column flat stretch of the lane (searched at build time). The CPU hero's path was also moved inside the desk edge (he started 5 cm past it), and the robotaxi passenger got a car-seat pose (the chair pose pushed her shins 0.34 m through the floor pan).
- **Second pass:** the flatter walk changed where the opener's hero stood, and a 1-block step then hid 55% of him (V-OCCL). The QA gate blocked the render, as designed. Now EVERY walking path in v2_minecraft is placed by `flatNear()` (the nearest flat run of 5-6 columns, searched at build time), not just the running beat.
- **Residual:** a 10 cm toe-dip warning (V-SINK) during the Minecraft run, from the foot rotation at contact. Warning only, accepted.

## F-061 "Folded arms" pose didn't fold the arms
- **Symptom:** every `POSES.cross` shot (Minecraft "on purpose", phones "which is funny") showed the arms out to the sides with the hands up by the shoulders, not folded. It was only noticed at full resolution. At contact-sheet size it read as "some pose".
- **Cause:** the elbow bend swings the forearm forward, and the shoulder's Y-twist then rotates that plane. For the LEFT arm (+x side), positive Y turns the forearm OUTWARD. `cross`, `scared` and `carry` had the sign backwards (`think` and `facepalm` were already right).
- **Fix:** `cross` = shoulders −0.22 forward, twist −0.8 (L) / +0.8 (R), elbows −1.75, so the forearms lie level across the chest. `scared` and `carry` twist signs were flipped the same way (not used in current videos).
- **Rule (pose convention):** to bring a forearm across the body, twist the shoulder **negative on L, positive on R**. Verify every new pose at full resolution from the front, not in a thumbnail.

## F-062 Author blindness (process failure)
- **Symptom:** an independent reviewer found problems in "finished" masters that I had looked at repeatedly: a counter contradicting the VO (Minecraft), subjects hidden behind geometry or the hero's own head (scope, CPU), a tile the VO names being out of frame (LLM), and captions on key on-screen text (phones, scifi).
- **Cause:** I review against what I *meant* to show, not what the frame shows. Stills at mid-beat also miss problems at the start and end of a beat.
- **Fix/Rule:** before calling a batch done, run a fresh-eyes review with no access to my notes, just the script and the current renders. Regenerate the review strips from the current masters first (the reviewer caught that my strips were 10-15 min stale).

## F-063 Hands read as planks
- **Symptom:** the reviewer read the scope hero's supporting hand (think pose) as an untextured tan slab or broken forearm. Raised hands in surprised poses read as flat boards.
- **Cause:** every pose that didn't set the fingers left them straight, so palm plus fingers made one flat 0.175 m box in line with the forearm.
- **Fix:** `pose()` applies a relaxed curl (fingers −0.55, index −0.4 rad) to any side whose fingers the pose doesn't set. Poses that set them (point, cheer) are unchanged, so the pointing index stays extended. The `think` pose tucks and curls the supporting hand. For the PS1 face-pop gag the arms stay down, so nothing covers the wall-through-face moment.

## F-064 The compare viewer silently broke
- **Symptom:** `out/_COMPARE/index.html` rendered a title and no videos. One of my scripted note edits inserted `couldn't` into a single-quoted JS string, and the whole script failed to parse.
- **Found by:** reloading the viewer in a browser after edits (0 sections).
- **Fix:** typographic apostrophe (’) in display text. `tools/compare.mjs` now syntax-checks the viewer script on every run (verified: passes the fixed file, catches the broken line).
- **Rule:** any hand-edited HTML/JS deliverable gets a syntax check after every edit, the same idea as F-057's swallowLint.

## F-065 Character fidelity far below the reference (user review)
- **Symptom (user screenshot):** a 3/4 close-up showed the face texture sliding over the cheek, a nose painted as two stripes (read as scratches), a thin helmet of hair with a strip hanging off the back, flat box ears, and a head that was just a sphere (no jaw, chin or brow). Clothing was flat colour boxes.
- **Reference study (`the reference videos`):** the reference heads are modelled (jaw, brow, nose geometry) with continuous skin textures and baked shading. Clothing carries painted folds, seams and lapels, and hair is a volume with a broken edge.
- **Fix:** head v3 (`engine/assets/head.js`) and clothing v2 (`engine/assets/clothes.js`). See ASSETS.md. Found and fixed while building them: a crown hole (hair UV v=1 sampled the transparent jagged row), a cone-shaped crown, the eye line sitting too high, and lapels folding over the shirt (sign error). The character lab scene (`videos/_charlab`) renders turnarounds, expressions and the cast lineup for every change.
- **Rule:** any character change gets a `_charlab` turnaround (0/30/60/90/135/180°) and a real-scene close-up before it ships.

## F-066 Imported rig: additive pose offsets piled up frame after frame
- **Symptom:** the `_riglab` axis probe reported a 0.5 rad foot twist moving the toe by 1 m, and x/y/z probes on the same bone gave identical results.
- **Cause:** `THREE.AnimationMixer` (via `PropertyMixer.apply`) only writes a bone when the sampled clip value *changed* since its last write. At a repeated clip time (a held pose, or a second commit in the same frame for a live screen), the bones kept the previous frame's offsets, and the new offsets were multiplied on top.
- **Fix:** `engine/assets/rig.js` samples the clip itself (`KeyframeTrack.createInterpolant()` per track, written every commit), so a commit is idempotent. The probe went back to sane, distinct numbers.
- **Rule:** anything that adds on top of an animation clip must restore the clip pose every frame. Verify with a numeric probe, not a still.

## F-067 Mirrored Euler arm poses came out one-armed
- **Symptom:** push-wall, typing and pointing poses built as mirrored bone-local Euler offsets gave one arm forward and the other folded at the chest.
- **Cause:** the model's idle frame is not left/right symmetric, so the same local rotation on each arm composes into different world directions at large angles.
- **Fix:** `aim()` in rig.js swings a bone so that its child points along a character-space direction (+X = the character's left). Mirroring is just negating x. `APOSES` (scared, hug, shrug, pushWall, typing, armsUp, armsOut, handOnWall, point, phone, rubEyes) are all aims. Euler offsets (`RPOSES`) are kept for small tweaks and the legs (crouch, sit, look).
- **Measured conventions** (rig.js header): UpLeg +x = hip flexion. Leg −x = knee flexion. Head/Neck +y turns the face to the character's left.

## F-068 A random maze can't be composed
- **Symptom:** 6 of 8 candidate cameras for the recurring "photo" shot of short #1 were blank walls at point-blank range. The rest had a pillar dead centre.
- **Fix:** `photoRoom()` (brkit.js) is a hand-authored layout: an alcove partition, a doorway into a second lit room and a wall stub for depth. The photo, the render/dream/never-existed beats and the furniture-store reveal all use it. The procedural maze is only used where depth and repetition are the point.
- **Rule:** hero compositions get authored geometry. Procedural layouts are for backgrounds.

## F-069 VO densify: my own self-check was stricter than the detector
- **Symptom:** the first densify run failed its own check ("removed-audio peak −45.8 dBFS > −49").
- **Cause:** the check limit (thr + 6 dB peak) didn't match the detector's definition of silence (RMS < thr AND peak < thr + 12). The flagged audio was a single 10 ms tick inside a −60 dBFS room-tone bed, not speech.
- **Fix:** the check now enforces exactly the detector's definition on every removed 10 ms window, plus the "voiced duration unchanged" check. All three VOs pass: voiced time changed by at most 15 ms, and whisper recovers every script word.
- **Related:** for "a hundred and twenty", whisper wrote "120", so the script alignment interpolated non-monotonic word times (25.12, 25.68, 25.67, 25.66…). These were hand-set from whisper's real token span in words.json. `ingest-vo.mjs` should enforce monotonic times for words matched to a single token (TODO).

## F-070 Validator false positives from single-sided geometry
- **Symptom:** V-OCCL errors ("77% occluded by game_ceiling / ceiling") on shots looking DOWN through a ceiling. From above the ceiling is back-facing and never drawn.
- **Fix:** those beats set `allow: { occlusion: true }`, with the reason in a comment. (The validator raycasts ignore face culling. A future fix is to skip back-facing hits.)
- **Also:** bright UI screens (white web pages) clipped 30-50% (V-HOT). Monitor screens now render at 0xc4 grey.

## F-071 Clear colour ≠ fog colour = a black hole at the end of the corridor
- **Symptom:** the unfinished Backrooms showed a black rectangle at the corridor's vanishing point.
- **Cause:** that variant used a black background and a yellow fog. Beyond the level's bounds, the un-fogged clear colour showed through.
- **Fix/Rule:** background = fog colour for any set whose geometry ends in view. Voids that should read as black get their darkness from geometry (the missing-tile planes) or from beat-level fog changes (`voidState` / `dollState`).

## F-072 The "predicted person" appeared at its faintest moment
- **Symptom:** in short #2 the brain's expected person was barely visible. It faded in and out with sin(πk), and it only cleared the corner wall at k≈0.75, when opacity was already falling.
- **Fix:** the ghost's path starts at the corner edge, with opacity 0.62 for the middle 65% of its walk and short fades at the ends. Checked in a 5 fps strip, not a mid-beat still (a mid still showed nothing wrong).

## F-073 Backrooms v3 first pass: fresh-eyes review found what my stills missed (F-062 again)
The first masters passed QA with 0 errors, but an independent review of 2 fps sheets from those masters found:
- **Same hero read as two people.** In the blue night bedroom his blue jacket merged with blue wallpaper, and under yellow light it read teal. Fix: warm tan bedroom walls plus a warm fill light, and glitch-slice overlays bridging the cut out of the bedroom and the cut into the Backrooms.
- **"Praying" instead of glitching.** The `scared` aim (hands in front of the face) read as prayer on a seated character. Fix: flailing `armsOut`, the sink goes all the way through the floor, and RGB-slice overlays.
- **Legless floating torso.** He walked into the wall legs-first, so his legs vanished before his body. Fix: he leans in head-first with a short stride and hands on the wall (`pushWall`), in a lit room.
- **1.5 s of flat red void in the noclip hook.** Fix: a split beat. He walks through, then looks back from outside, where the corridor reads as a floating paper box.
- **Unreadable reveals.** The blog header was cropped, the forum replies were tiny, and the year counter reached 2024 early and spoiled the 2024 beat. Fix: the full page straight-on, one big reply at a time, and the counter stops at 2023.
- **Payoff didn't read.** Fix: a split room. Showroom sofas on the left, hobby shelves on the right, a hazard-tape line between them, a "HOBBY SHOP - COMING SOON" banner, and the hero standing on the line.
- **Brain = "pink balls".** Fix: ridged-noise gyri with dark grooves (vertex colour), a fissure and cerebellum, and a 3/4 profile view.
- **"One side only" was never shown.** Fix: the camera orbits past the plane, so the panel vanishes, then a dashed outline and "NOT DRAWN".
- **Floating slabs.** Troffer frames seen from above looked like floating slabs. Fix: hide ceiling-height objects once the camera rises above 2.55 m (`ceilingBits`).
- **Rule:** a QA pass is not a quality pass. Every batch gets a review from sheets of the actual masters before it ships, and a second review of the re-render.

## F-074 A reset that re-poses: the hero "walked" while seated in mid-air
- **Symptom (2nd review):** in noclip, walking into the bedroom wall showed a crouched, seated figure floating off the floor with its shadow below.
- **Cause:** the video's `update()` calls `seatHero()` every frame, which *adds* the sit offsets. Beats that stood the hero up then added a walk on top, so he got sit + walk. Origin's corkboard beat had the same leak.
- **Fix:** standing beats in a set whose `update()` poses the hero start with `ru.reset(t)`.
- **Rule:** `update()` should only reset. If it has to apply a default pose, every beat that needs a different base pose resets first.

## F-075 The foot lock floated a floor-sit
- **Symptom:** after landing "on the carpet" the hero sat in mid-air, about 0.35 m up.
- **Cause (the _riglab probe):** `ground()` pins the *lowest ankle* to the floor. With bent knees the feet hang below the hips, so the hips stay 0.36 m up.
- **Fix:** a floor-sit keeps the thighs flat and the knees straight (`FLOORSIT`: UpLeg 1.56, feet 0.35 toes-up). The foot lock then lands the hips at floor level.

## F-076 Partial bodies read as broken rigs, not as "glitching" (2nd review)
- **Symptom:** sinking through a chair showed a torso with no legs, then a head alone on the carpet. Walking into a wall showed a headless torso.
- **Fix/Rule:** for a supernatural exit (glitch out, noclip), remove the WHOLE body at once: stutter visibility, lateral jitter, heavy vertex snap, and bold full-width glitch bars in bursts (thin 1-px lines read as render artifacts). Then MATCH-CUT to the arrival with the same pose from the same camera side, so the viewer knows it's the same person.

## F-077 A bone-name prefix rule ate the "rig" in "Right"
- **Symptom:** the first GLB character load crashed (`getWorldPosition` of undefined). No right-side bone was found.
- **Cause:** the name normaliser stripped a bare `/^rig/` prefix (meant for `rig:`/`rig_` exports), so "rightupleg" became "htupleg".
- **Fix/Rule:** strip prefixes only together with their separator (`mixamorig:`, `armature_`, `rig:`), and log the bone-name → canonical-name map on first load of any new rig (`videos/_cliplab` does this).

## F-078 GLTFLoader renames bones (the side marker vanished)
- **Symptom:** the motion library failed to load. No left or right leg bones were found in the Quaternius rig.
- **Cause:** three's GLTFLoader passes node names through `PropertyBinding.sanitizeNodeName`, which strips `.` `:` `[` `]` `/`. So `DEF-thigh.L` arrives as `DEF-thighL` and the `.L` side suffix disappears.
- **Fix/Rule:** `canonName()` also accepts a bare trailing `L`/`R` after a lowercase letter or digit. A table test covers Meshy, Rigify-sanitised and Mixamo names. Always log the canonical bone map for a new rig (`videos/_cliplab` prints both).
