---
name: tabletop-miniature-world
description: Makes a finished 9:16 Tabletop Miniature World short - a story told as a tiny toy diorama on a wooden desk with tilt-shift depth of field, tiny workers and real-size giant objects (how X is made, giant-hand rescue, history on a tabletop, tiny daily life). Built in code: props that need real shapes modelled in Sculta (GLB), the diorama animated and rendered with three.js in headless Chrome; voiceover cloned from the user's own 10-second clip with LuxTTS (Kokoro fallback), MusicGen music, captions in 8 signature styles kept off the subjects. Use for /tabletop-miniature-world or any miniature, tilt-shift, toy-world or tiny-workers video.
---

# Tabletop Miniature World

A story told as a toy world on a desk. Everything sits on a long wooden tabletop: plastic-toy workers in hard hats,
clay mounds, toy buildings, conveyors and machines, and now and then a real-size object (a pencil, a cup, a hand) that
towers over them. Strong shallow depth of field gives the tilt-shift "it's tiny" look. One shot per script line, hard cuts
on the line starts; every shot has its own slow camera move (glide down, track, push in, crane, orbit, pull back).

All geometry is built in code: kit props in three.js, and any prop that needs a real shape (gears, tools, machines)
modelled in Sculta and loaded as a GLB. No AI images, no stock. One route: **Sculta models (optional) -> three.js story ->
`render.mjs` -> `compose.py`**. Working example: "How a pencil is made" (35 s) - `scripts/mini/stories/pencil.js`. Copy
the structure, never the sets.

## 0. Setup (silent, once per machine)

```bash
bash <skill>/scripts/setup.sh          # in the project folder; uses uv; ~/.shortvoice/venv + ~/.shortvoice/node + ./sfxkit
PY=~/.shortvoice/venv/bin/python; S=<skill>/scripts
```
Always install with `uv` (never plain pip). Rendering needs headless Chrome: `CHROME_PATH`, else an installed
Chrome/Chromium, else the `chrome-headless-shell` cached by hyperframes / puppeteer (`~/.cache/hyperframes/chrome/...`,
`~/.cache/puppeteer/...`; `npx hyperframes doctor` downloads one). Modelling needs Sculta: setup reports the binary
(`$SCULTA`, `sculta` on PATH, `~/.montage-studio/bin/sculta`, `~/src/sculta/target/release/sculta`, else `npx -y sculta-3d`).

## 1. Voice first - ask this before anything else

1. `$PY $S/audio/voice.py profiles`. If one exists, ask: **reuse the saved voice "<name>" or record a new one?**
2. New voice (or none): show the line from `$PY $S/audio/voice.py line` and ask for a clip of **at least 10 seconds**
   (quiet room, phone mic fine). They may skip and use a stock voice.
3. `$PY $S/audio/voice.py check <clip> --save <name>`; if it fails, say exactly why and ask for another take.
4. No clip: Kokoro voice - `am_michael` (default), `af_heart`, `bm_george`, `bf_emma`.
5. Only the user's own voice or one they have permission to use; never a public figure.

## 2. Idea -> script (approval gate 1)

- Ask only what is missing: topic or "give me ideas"; length default 30-40 s.
- Story types (pitch one of each when asked): **How X is made** (tiny crews run the factory for an everyday object),
  **Giant-hand rescue** (a real-size object or hand fixes a tiny-world problem), **History on a tabletop** (a real event
  re-staged as a diorama), **Tiny daily life** (a cosy slice of life in a toy town).
- Non-fiction: research first (web search), real facts only, hedge disputes, no invented quotes or numbers.
- Script: 5-8 lines, 80-110 words; one line = one shot; line 1 shows the most curious image; the last line pays off,
  ideally with the real-size object in the toy world. Mark one keyword per line with `*asterisks*`.
- Show: the script, word count / estimated length, a shot table **line | set on the desk | what moves | camera move |
  giant object**, the suggested caption style (section 5) and why, the music prompt, sources. Wait for approval.

## 3. Audio

```bash
$PY $S/audio/voice.py say script.txt audio --ref <profile> --gap 0.45 --max-wps 3.0   [--engine kokoro --kokoro-voice am_michael]
$PY $S/audio/words.py audio
$PY $S/audio/music.py "<music prompt>" <duration+0.5> audio/music.wav &     # MusicGen small; MLX on Apple Silicon
$PY $S/cues.py . cues.json --extra "shimmer-medium-soft@<t>,celebration-popper@<t>"   # pop per cut + named hits
$PY $S/audio/mix.py audio --music audio/music.wav --cues cues.json --sfx sfxkit --dur <duration>   # -14 LUFS
```
Music prompt: genre, instruments, mood, tempo, "no vocals"; never an artist. Toy stories suit marimba, glockenspiel,
pizzicato, ukulele, light claps.

## 4. Build the story

Write `story.js` in the project folder (copy `mini/stories/pencil.js`). Its shape:
- constants: `STAGE` (bg, table colour), `CAPTION_STYLE`, `ACCENT`, `MUSIC`.
- `build(K, scene, lines, T)` (may be `async`, to `await K.glb(...)`) makes every set once, side by side along x on the long desk (sets ~80 units apart), and returns
  `update(t)` (always-on motion: walking crews, smoke, conveyors) and `shots`: one per script line with
  `line`, `area`, optional `update(t, u)` (u = 0..1 through the shot), `camera(t, u)`, `subjects(t, u)`.
- The runner calls **every** shot's `update` each frame (past shots at u=1, future at u=0), so objects never leak between shots.
- Cameras: `camera(t, u)` returns `{pos, look, focus?, band?, blur?, fov?}`; the example's `cam(target, dist, elev, azim)`
  is built on `K.orbit()`. For 9:16 keep sets compact in width and spread in depth; distance 35-60 for a set, up to ~110
  for a reveal; elevation 35-65 degrees. Coordinates: x right, y up, z toward viewer; 1 unit = 1 cm of tabletop.
- Tilt-shift: `K.tiltShift()` is a screen-space post pass, two separable Gaussian blurs (horizontal, then vertical) whose
  radius grows with distance from a sharp horizontal strip. The strip centres on the screen height of `focus` (default
  `look`), projected through the camera every frame (`K.focusY`); `band` is its half-height (0.1 = 10% of the frame
  above and below; 0.06 very tiny, 0.16 gentle) and `blur` the max radius in px (default 14; 20+ for a strong toy look).
  The final pass also lifts saturation and adds a vignette. `render.mjs` writes the strip to `subjects.json` so captions sit
  in the blur.
- Kit props (`kit.js`): `worker` (+`animWorker` walk/work/cheer), `mound`, `box`, `cyl`, `building`, `tree`, `kiln`,
  `smoke`, `conveyor`, `slat`, `pencil`, `hand` (+`curl`). Build new props from boxes, cylinders, spheres; keep the
  plastic-toy materials (`toy()`), bright primaries, soft clearcoat.
- Sculta props (optional; for shapes the kit cannot fake - gears, tools, machines, a giant real-size object):
  1. Write `models/<name>.sculta` next to `story.js` (language: `.agents/skills/sculta/SKILL.md` or `sculta spec`;
     Z-up, keep `mat(...)` colours bright and toy-like, metallic low).
  2. `python3 <repo>/engines/sculta/build.py .` -> `assets/models/<name>.glb` (Y-up, part names kept as node names) and
     a 4-view `<name>.png` to check it alone. A model that is not watertight fails the build: fix the script.
  3. In `build`: `const gear = await K.glb('assets/models/gear.glb', { height: 6 })` -> a Group resting on y=0, centred
     on x/z; place it like any prop; named parts are in `gear.userData.parts` for animation. Size it for the toy scale:
     Sculta GLBs are in metres while the kit is 1 unit = 1 cm, so pass `height` in kit units (a worker is ~2.2) or
     `scale: 100` for true size. Metal reads near-black without an environment map, so `glb` caps metalness at
     `maxMetal` (0.35).
  `render.mjs` serves files from the story's folder first, then the project folder, and `three/addons/*` (GLTFLoader).
- Giant objects are true-to-scale against 2-unit-tall workers (a pencil ~56 long). Never real logos or brands.

## 5. Captions

Eight signature styles (`scripts/captions/captions.py`); suggest one per video, say why, let the user swap:

| # | id | Looks like | Suggest for |
|---|---|---|---|
| 1 | `punch` | heavy caps with a hard extruded shadow, each word punches in | high-energy facts |
| 2 | `wipe` | phrase waits dim, accent wipes through each spoken word, glow | emotional, slice of life |
| 3 | `slide` | caps with a colour box springing word to word | step-by-step "how it's made" |
| 4 | `terminal` | monospace typing + block cursor | mystery, secret factories, tech |
| 6 | `sticker` | phrase on a tilted die-cut sticker that slaps on | toy worlds, food, kids (default here) |
| 7 | `ring` | words orbit a round subject (coin, plate, globe); falls back to punch | round hero objects |
| 8 | `focus` | serif italic lead-in + spaced caps keyword, racks from blur to sharp | calm, history dioramas |
| 9 | `stack` | small lead-in, then the keyword slams in huge | one number or word per beat |

Placement never covers a subject: it stays in the Shorts safe area (top 288, bottom 422, right 130, left 65 px clear),
off every `subjects` box, out of the sharp tilt-shift strip (so captions sit in the soft blur), on the calmest area.

## 6. Render (approval gate 2 = test stills)

```bash
python3 <repo>/engines/sculta/build.py .                                   # only if models/*.sculta exist
node $S/render.mjs story.js . --times <mid-time of each line, comma-separated> --out stills --pages 1
$PY $S/compose.py . sheet.jpg --sheet 6 --frames stills --style sticker   # look, fix, show the user, wait
node $S/render.mjs story.js . --pages 2                                   # all frames -> frames/ (~0.3-0.6 s/frame)
$PY $S/compose.py . out/<name>.mp4 --style sticker --accent 255,92,56
```
Check before showing anything: subjects in frame and not cut off, nothing from another shot leaking in, the giant object
reads as giant, the sharp strip lands on the action, captions off subjects and inside the safe area. After the final
render: `ffmpeg -i out.mp4 -af ebur128=peak=true -f null -` (~-14 LUFS, peak <= -1.5 dB) and a 12-frame sheet from the
MP4. Deliver with one line: size, length, voice, caption style.

## 7. Gotchas

- The tilt-shift is by screen position, not true depth of field: anything at the strip's height stays sharp whatever its
  distance. Put the action on the strip and keep tall foreground props out of it; tighten `band` / raise `blur` for a
  tinier look, widen `band` / lower `blur` for less.
- Scale: kit units are cm (worker ~2.2 tall, a real pencil ~56 long); Sculta GLBs come in metres - always size with
  `height` (or `scale: 100`), or the model loads as a speck.
- Shots sit far apart on one long desk (the table is 2400 x 1200 centred at x=400); keep `area` values inside it.
- Hide props that belong to a later moment with `visible` inside that shot's `update`.
- Workers placed on props clip through them - check the stills.
