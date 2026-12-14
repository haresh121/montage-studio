# Cinematography Rules

A shot is a **promise to the viewer**: "look at *this*". Everything here exists to keep that promise, and most of it is enforced by `engine/core/validate.js` (codes in brackets → `docs/FAILURES.md`).

## Shot anatomy (`E.shot({...})`)
```js
E.shot({
  name: 'B3a CPU macro', set: 'board', dur: 5,              // or t0/t1
  pos:  [[x,y,z], ...],  look: [[x,y,z], ...] | Object3D,    // Catmull-Rom, arc-length parametrised
  fov: 40 | [a,b], ease: 'drift', roll: 0 | [a,b],
  shake: { amp: 0.002, rot: 0.08, freq: 0.35 },              // deterministic handheld (fbm)
  subjects: [obj, ...],                                       // what the shot PROMISES to show
  post: { dof: {focus, range, max} } | (u, lt) => ({...}),
  clearance: 0.12, near: 0.05,                                // macro shots: clearance 0.03, set near 0.01
  allow: { crop, occlusion, foreground, clip, fastPan, unsafe },
})
```

## 1. Every shot has one subject
- Name it in `subjects`. The validator checks it is on screen [V-OFFSCR], not cropped [V-CROP < 80% unless it fills the frame], big enough [V-TINY], not hidden [V-OCCL], and centred inside the Shorts safe area [V-SAFE: x 0.06-0.9, y 0.1-0.8].
- Nothing else may dominate the frame from close range [V-FG]. Deliberate "dirty" foreground framing must be declared with `allow.foreground`.

## 2. Portrait (9:16) framing (F-023)
- The frame is **narrow**: horizontal FOV ≈ 0.56 × vertical. A 45° vertical FOV sees only ~26° across.
- Compose **vertically**: subject in the upper-middle third, caption band at 0.70 H, bottom 20% reserved for platform UI.
- Comparisons (A vs B) are stacked in depth or height, never left/right.
- Rotating subjects need width margin for their widest pose (spouts, handles) - the teapot needed 3.3 m at 36°.

## 3. Camera never touches the world (F-010)
- 12 cm clearance from all geometry (`clearance`), 3 cm for macro shots with `near: 0.01`.
- Never inside a solid [V-INSIDE] and never below ground [V-UNDER].
- Low angles (console hero at 13 cm) lower `clearance` explicitly. That's a choice, not an accident.

## 4. Movement
- Default ease `drift` (slow in/out, linear middle). Cameras should feel carried, not animated.
- Handheld amplitude: 2-4 mm for macro, 6-10 mm for room shots, ~2 cm for walking shots.
- Turn rate ≤ 45°/s unless the cut is designed as a whip [V-WHIP].
- Every move has a reason: **push-in** = attention/revelation, **pull-out** = context/scale, **orbit** = examine an object, **dolly along** = journey or process, **crane down** = arrival.

## 5. Editing
- Shots ≥ 1.2 s [V-SHORT]. Typical length 3.5-11 s. Hold demos until the effect has been seen at least twice.
- Cuts within one set must change angle ≥ 20° or distance ≥ 0.6 m [V-JUMP].
- Cuts between sets use a 3-frame dip (`hooks.post` in video 1) so they read as scene changes, not glitches.
- Open on the most striking image you have (hook < 1 s). Close with a callback to the opening set.

## 6. Educational visuals
- **Prove it on screen.** For each claim, ask: *would this frame look different if the claim were false?* (F-026). Examples: snapping shown as a float vs integer pair; affine shown on a huge quad, then subdivided with wireframe; painter's sort shown far→near with a counter, then a punch-through error.
- Numbers belong on screen (callouts, HUD panels) at the moment they're said.
- Diegetic text (on CRTs, phones, chips) beats overlay text when it can be read.

## 7. QA loop (every video)
1. `node render/render.mjs stills <slug> mid` → contact sheet, then look at it and critique every frame.
2. `node render/render.mjs qa <slug>` → fix every error, and judge every warning.
3. `node render/render.mjs video <slug> --preview` → extract frame strips over animated beats (`ffmpeg ... tile`).
4. Final: `node render/render.mjs video <slug>` (refuses if QA has errors; F-027).
