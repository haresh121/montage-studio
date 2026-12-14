# Scene API: writing `videos/<slug>/scene.js`

Start from `videos/hello_ps1/scene.js` (every system used once) or `node tools/new-video.mjs <slug>`, which copies it.

## 1. Module contract
```js
export default {
  meta: { title, fps: 30, res: [540, 960], snap: 1.5, audio: 'vo.wav', duration /* optional, else from shots */ },
  async build(E) {               // runs ONCE: build every set, character and prop here, never per frame
    ...
    E.beats([...]);              // or E.shot({...}) for hand-timed shots
    return {
      update(t, info) {},        // every frame, FIRST: reset shared state
      post(t, info) { return {} },   // per-frame post overrides
      overlay(ctx, t, info) { return true },   // 2D at internal res (captions, bigText, callouts); return true if drawn
      audio: { music: {...}, sfx: [...] },     // opt-in music/SFX (VOICE.md §5)
      duration,                  // optional override
    };
  },
};
```
`info` = `{ t, shot, set, u, lt, cam, look, frame }`: `lt` is seconds into the shot, `u` is 0..1 progress through it.

## 2. `E` (the engine API)
| Member | Use |
|---|---|
| `THREE, ps1, T, toTex, paint, canvas, geo, text, prng, EASE, moves, Path, G` | libraries (see below) |
| `W, H, fps, words, cam, base` | internal res, timing data (`words.json`), the camera, the video's folder URL |
| `E.set(name, { fog:{color,near,far}, ambient, hemi:{sky,ground}, post, near, far, background, wrap })` | new set (scene + lighting + post) |
| `E.shot({...})` | hand-built shot (CINEMATOGRAPHY.md has the full field list) |
| `E.beats(list, {lead:0.05, tail:0.45})` | VO-anchored shots (§3) |
| `E.at(phrase, fallback, nth)` | time the VO starts saying `phrase` (throws if not found: that's a script/VO mismatch) |
| `E.voEnd()` | end of the last word |
| `E.camFor(subject, size, opts)` / `E.frame(...)` | auto-framed camera (§4) |
| `E.rtt({ set, w, h, cam: (t) => ({pos, look, fov}), active })` | render another set live onto a texture (a game on a CRT, a security monitor) |
| `E.shotNamed(prefix)` | find a shot |
| `G.uSnap.value` | global vertex snap (1 px default; 3-5 for an "extra wobbly" demo, reset in `update`) |

## 3. Beats
```js
E.beats([
  { at: 0, set: 'office', cam: E.camFor(hero, 'MS', { az: 70, move: 'push' }), subjects: [hero], do: (lt, u, t, info) => {...} },
  { at: 'walked into your', nth: 0, set: 'study', cam: { pos: [[x,y,z],[x,y,z]], look: [[...],[...]], fov: 45, ease: 'linear' },
    subjects: [obj], allow: { crop: true }, cut: 'hard' | 'dissolve', xf: 0.35, flash: 0.4,
    shake: { amp: 0.004, rot: 0.1, freq: 0.4 } | null, post: { dof: { focus, range, max } }, clearance: 0.03, near: 0.01, name: 'b03 gag' },
]);
```
- `at`: a phrase (lowercase words, punctuation ignored) or seconds. The first beat is always t = 0. The cut lands `lead` s before the word onset.
- Beats must be in VO order and at least 0.35 s apart, or `E.beats` throws at build time (duplicate phrase → use `nth`).
- `subjects`: what the shot promises. The validator checks it is visible, uncropped, unoccluded, big enough and in the safe area.
- `allow`: declare deliberate exceptions (`crop`, `occlusion`, `foreground`, `clip`, `fastPan`, `unsafe`, `float`). Every `allow` should have a comment saying why.
- Default handheld is subtle (`amp 0.002`). Pass `shake: null` for a locked-off shot.

## 4. Framing: `E.camFor(subject, size, opts)`
- Sizes: `ECU CU MCU MS FS WS INSERT`. The distance is solved from the subject's real bounding box, the FOV (40° for CU/ECU, else 45°) and the 9:16 aspect. People (anything with `userData.rig`) use body landmarks, so CU = the face.
- `az` (degrees, **relative to the subject's facing**; 0 = in front), `el` (default 5), `fov`, `fill`, `dist`, `offset: [x,y,z]`, `shift` (screen-space vertical bias, default 0.08, so the subject sits above the caption band), `rel: false` for world azimuth.
- `move`: `push` (default, 8% closer), `pull`, `drift` (lateral), `rise`, `orbit` (`deg`), `to` (`to: 'CU', toSubject`), `still`. `amt` scales the move.
- `camFor` is evaluated at **build time**, from where the subject is then. If a beat moves the subject, frame its final spot by hand, or place the subject before calling `camFor`.
- Seated hero facing a desk: his front is toward the desk, so `az` 0 puts the camera inside the monitor. Use `az` 60-100.

## 5. Sets, props, lights
```js
const S = E.set('kitchen', { fog: { color: 0xe0d8c8, near: 6, far: 16 }, ambient: 0x4e4a44, hemi: { sky: 0x9a968e, ground: 0x5a4c3c }, post: { ...LOOKS.interior } });
S.add(room({ w: 4, d: 4, h: 2.6, floor: T.wood(), wall: HT.wallpaper('#d8ccb0', '#cec2a6'), ceiling: T.ceiling(), openings: { e: [{ x: 0, w: 1.2, y0: 0.9, y1: 2.1 }] } }));
S.dir([-0.8, -0.55, -0.15], 0xfff0d8, 0.62);            // ≤ 2 directional lights
S.point([0, 2.35, 0], 0xfff4e4, 0.85, 6.5);             // pos, color, intensity, range: 8 most relevant per frame
const t = table(); S.prop(t, { name: 'table' }); S.placeOn(t, 0, -1);                       // registered = validated
S.prop(mug, { name: 'mug', allowOverlap: ['table'] }); S.placeOn(mug, 0.1, -1, { surfaces: [t.getObjectByName('table_top')] });
S.onUpdate((t, info) => { fan.rotation.y = t * 4; });   // runs after the beat's do()
S.attach(obj, [0, -0.1, -0.4]);                         // camera-attached (POV hand)
S.billboard(sprite);                                    // always faces the camera
```
- `S.prop(obj, { ground, solid, hangs, allowOverlap })`, then `placeOn` at the FINAL position (F-028). Unregistered meshes still render but aren't checked for floating or intersecting. Use `obj.userData.noCollide = true` for decorations the camera may pass near.
- Every light is motivated by a visible emissive. One cool and one warm source per set (F-029). Point light `range` should just reach its surfaces.
- If fog colour ≠ background, the end of a corridor becomes a black hole (F-071). Leave `background` unset, so it follows the fog.

## 6. Materials & geometry
- `E.ps1({ map, color, emissive, emissiveMap, vcol, lit, affine, alphaTest, transparent, opacity, env, envStr, spec, specPow, fog, side, uvScale, uvOffset, lightMul, depthWrite })`: the only material to use. `affine` 0.7 for props, 0.35-0.4 for floors and walls, 0 for UI planes.
- `geo.mesh(geometry, matOptsOrMaterial, { x, y, z, rx, ry, rz, s, name })`: a named mesh (names show up in QA messages, so name everything).
- `geo.box(w,h,d,{mpr, maxEdge})`, `plane`, `wallPlane`, `cyl`, `lathe`, `merge` are **subdivided** (maxEdge 0.5; 0.35 for hero floors) with world-space UVs (`mpr` = metres per texture repeat), so affine warp doesn't swim (F-001).
- `geo.blobShadow(w, d, {strength, inner})` under every grounded object. `geo.decal(material)` for anything coplanar (F-004). `geo.heightAO(g)` darkens bases. `geo.textPlane(str, {h, color, bg, font})` for diegetic signs. `geo.wire(g)` for wireframe explainers. `geo.sitOn(obj, y)`.
- Custom `BufferGeometry` MUST have `normal` and `uv` attributes or the PS1 shader renders black (F-044).

## 7. Textures
`T.noise, tiles, ceiling, wood, metal, concrete, grass, bark, leaves, label, blob, envSoftbox`. All memoised by key. Custom: `T.draw('key', w, h, (ctx, w, h) => {...})` (16-128 px, posterised). Animated screens: `liveTex(w, h, (ctx, t) => {...})`, redrawn in `S.onUpdate` (F-008/F-054). Keep alpha binary. Use fictional brands only.

## 8. Text & overlays (`E.text`)
```js
const caps = text.makeCaptions(E.words, { maxWords: 4, maxChars: 20, pause: 0.25 });
text.captionsShort(ctx, caps, t, E.W, E.H);                                    // the reference caption style
text.bigText(ctx, '124 DAYS', E.W / 2, E.H * 0.18, { size: 64, color: '#6aff3a', appear: Math.min(1, info.lt / 0.25), rot: 0 });
text.callout(ctx, E.cam, worldVec3, '2 MB', E.W, E.H, {...});               // anchored to a 3D point (F-023)
text.drawText(ctx, str, x, y, { size, color, outline, font });
text.typed(str, t, t0, cps);  text.panel(ctx, x, y, w, h, {fill, border});
```
Fonts: VT323 (body), Silkscreen (tiny HUD), Press Start 2P (titles). Keep bigText inside x 6-94% during its pop-in overshoot (F-055). Put captions where they don't cover on-screen text the VO is reading.

## 9. Post
`DEFAULT_POST` ← `set.post` ← `shot.post` ← `hooks.post`. Keys: `exposure contrast saturation gamma lift gain bloom bloomThresh bloomKnee vignette grain bits dither fade fadeColor flash chroma letterbox scan shoulder dof`. Start from `LOOKS.day | interior | night | void`.

## 10. Kits you can reuse (`videos/_kit/`)
- `v2kit.js`: `office90s(E, {screen})` (bright 90s office, hero seated at a CRT, console, jelly), `voidSet(E, name, 'circuit'|'flesh'|'goo'|'water'|'purple'|'gold')`, `povRig`, `photoScreen`, `daySky`, `jelly`. It re-exports `castMember, phone, chip, crtTV, greyConsole, LOOKS, VOIDS, POSES`.
- The Backrooms kit (`brkit`, `brsets`, `brliminal`, `brgame`): a liminal maze with flickering troffers, a night bedroom, an empty mall, school, waiting room and office floor, a brain void, an exit door, a shadow figure, and a 90s stone game level with single-sided walls. `nightRoom`/`brsets` use `rigged()`, which needs your own FBX character (the original's isn't shipped). Swap in `glbCharacter` or `castMember`.
- The full builder catalogue is in ASSETS.md.
