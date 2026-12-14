# v2 Production Workflow (reference-standard)

The pipeline that produced `videos/v2_*`. Every step has a check, and the standards it enforces live in `COPYWRITING.md`, `VISUAL_STANDARD.md`, `MEASUREMENTS.md` and `FAILURES.md`.

## 1. Script (one phenomenon, one causal chain)
1. Write `videos/<slug>/vo.txt` (90-135 words) using the hook formulas in COPYWRITING §3.
2. `node tools/lint-script.mjs videos/<slug>/vo.txt` must pass. It fails v1 scripts by design.
3. **Double-check pass**: add every factual claim to `docs/FACTCHECK_*.md` with a status ([yes] / [partly] softened / [no] removed). Do this as a separate pass, not while writing.

## 2. Voice
- Any TTS: speed **1.2x**, highest quality, WAV. Paste the exact `vo.txt` text.
- `node tools/ingest-vo.mjs <slug> latest --lead 0.03` → `vo.wav` (−16 LUFS, first word < 0.1 s) + `words.json` (whisper large-v3-turbo + DTW, aligned to the script so the captions show the exact words).
- Target 3.2-3.6 words/s (reference median 3.44).
- **v3 dense narration (Backrooms shorts):** generate at **1.1x** (the console speed slider is index 4 of 0-8), then close the gaps before ingesting:
  `python tools/densify.py videos/<slug>/vo_raw.mp3 videos/<slug>/vo_dense.wav`
  - Silence = 10 ms windows with RMS < −55 dBFS AND peak < −43 dBFS.
  - Every voice region is padded (50 ms after the offset, 35 ms before the onset) and never touched.
  - Gaps shorter than 160 ms (stop closures inside words) are left alone.
  - Longer gaps shrink toward 100 ms (capped at 180 ms): `keep + 0.2·(G − keep)`. The cut comes out of the middle of the silence with a 10 ms equal-power crossfade.
  - Self-checks (the run fails if either fails): every removed window must be sub-threshold, and voiced duration in = out (±1%). It writes `vo_dense.densify.json` (cuts + time map).
  - Then `node tools/ingest-vo.mjs <slug> videos/<slug>/vo_dense.wav --lead 0.03` and check that whisper recovered every script word.
  - Result on the three v3 VOs: 38.1→35.1 s, 39.8→36.3 s, 40.3→35.6 s (3.1-3.4 words/s).

## 3. Beats (VO-anchored hard cuts)
```js
E.beats([
  { at: 'If you shrank', set: 'study', cam: E.camFor(hero, 'MS', { az: 10, move: 'push' }), do: (lt, u, t) => { ... } },
  { at: 'walked into your', set: 'study', cam: { pos: [...], look: [...], fov }, subjects: [...] },
  ...
]);
```
- One beat per clause, so a cut lands every 1-3.5 s (reference median shot 2.3 s).
- The cut lands 0.05 s before the anchor word's onset. `E.beats` validates set names and ordering at build time.
- Cameras come from `E.camFor(subject, 'ECU'|'CU'|'MCU'|'MS'|'FS'|'WS'|'INSERT', {az, el, move, fov, fill})`. The distance is **solved from the subject's real bounding box** and the 9:16 aspect (`engine/core/frame.js`), so subjects fill the frame instead of floating in empty space.
- `do(lt, u, t, info)` sets that beat's state: pose, face, props, demo mode. The video's `update()` resets shared state every frame, before the beat runs.
- **Order per frame:** `update()` resets → beat `do()` sets → `set.onUpdate()` consumes. Anything that *reads* beat state (live screen textures, scope traces) must redraw in `set.onUpdate`, or every cut shows one stale frame (F-054).
- Explicit cut types: `cut:'dissolve'` (match-dissolves only), `flash:0.4` (impact beats).

## 4. Look
- `LOOKS.day | interior | night | void` (`engine/core/post.js`): bright and readable, with the PS1 signature carried by geometry, textures and vertex snap (`meta.snap: 1.5` at 540×960), not by darkness.
- Internal resolution 540×960. The final render is ×4 nearest-neighbour to 2160×3840 HEVC.

## 5. Captions & overlays
- `text.captionsShort(ctx, makeCaptions(words, {maxWords:4, maxChars:20, pause:0.25}), t, W, H)`: small, yellow, lowercase, centred at 0.665 H.
- `text.bigText(ctx, '2 MB', x, y, {size, color, appear})` for key numbers and punchlines (pop-in with overshoot).

## 6. QA loop (must pass before a final render)
1. `stills <slug> mid --cols 6 --sheet 0.5`: read every beat as its caption plays. Ask: is the noun or verb being said actually on screen?
2. `qa <slug>`: 0 errors. Every warning is either fixed or intentional (documented in the beat with `allow`).
3. `video <slug> --preview`, then frame strips (`ffmpeg ... fps=4,tile`) on gags and animated beats.
4. `video <slug>`: the final render is QA-gated.
5. `node tools/analyze-ref.mjs` measures the result with the same method used on the reference shorts.

## 7. Character kit quick reference
- `castMember('hero'|'friend'|'woman'|'doctor'|'scientist'|'kid'|'worker', overrides)`, all original designs.
- `userData.pose(POSES.x)`, `pose(seated(POSES.x))`, `pose(walkPose(phase, amt))`, `face('shock'|'scream'|'smug'|...)`, `look(x,y)`, `blink(0|1)`, `hold(obj,'R')`, `headWorld()`, `eyesWorld()`.
- POV: `povRig(E, set, heldObject)` then `setVisible(true)` inside the beat.
