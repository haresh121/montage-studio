---
name: animated-figurine-shorts
description: Makes a finished 9:16 animated figurine short - chibi collectible figurines that come alive on shelves, desks and tiny sets, in four looks (vinyl designer toy, clay stop-motion, felt plush, painted porcelain). For toys-come-alive stories, emotional moments, funny skits and product/ad stories, with a recurring cast. Built in code: props and sets that need real shapes are modelled with Sculta, then everything is animated and rendered with three.js in headless Chrome; narration cloned from the user's 10-second clip with LuxTTS (Kokoro fallback), character dialogue in Kokoro voices as speech bubbles with moving mouths, MusicGen music, 8 caption styles. Use for /animated-figurine-shorts or any figurine, toy, collectible or plush character short.
---

# Animated Figurine Shorts

Small collectible figurines - big heads, tiny bodies, blinking eyes, mouths that move with their voices - acting out a
short story on a shelf, a desk, a bed or a little set. The camera sits at figurine height with soft depth of field, so
they feel like real toys filmed up close. Character lines are speech bubbles pointing at whoever speaks; an optional
narrator uses the user's cloned voice. Everything is built in code - no AI images or video.

Working example: `scripts/fig/stories/night_shelf.js` ("Night shelf": two vinyl figurines wake up at night, a cat paw
arrives) with its optional Sculta prop `scripts/fig/stories/models/alarm_clock.sculta`. Copy the structure, never the
story or cast.

One route: **Sculta models** (optional: `models/*.sculta` -> `assets/models/*.glb`) -> **three.js story** (`story.js`)
-> **`render.mjs`** (frames) -> **`compose.py`** (captions, bubbles, audio).

## 0. Setup (silent, once per machine)

```bash
bash <skill>/scripts/setup.sh          # in the project folder; uses uv: ~/.shortvoice/venv, ~/.shortvoice/node, ./sfxkit
PY=~/.shortvoice/venv/bin/python; S=<skill>/scripts
```
Always install with `uv`. Setup prints the Sculta binary and the headless Chrome it found. `render.mjs` uses
`CHROME_PATH`, else an installed Chrome, else the headless shell that hyperframes / puppeteer downloaded
(`npx hyperframes doctor` once gets one). Sculta is found by `<repo>/engines/sculta/build.py`: `$SCULTA`, `sculta` on
PATH, `~/.montage-studio/bin/sculta`, `~/src/sculta/target/release/sculta`, then `npx -y sculta-3d`.

## 1. Voice first - ask before anything else

1. `$PY $S/audio/voice.py profiles` -> ask **reuse saved voice "<name>" or record a new one?**
2. New: show the line from `$PY $S/audio/voice.py line`, ask for **at least 10 seconds**, check with
   `$PY $S/audio/voice.py check <clip> --save <name>`; explain any failure and ask again. No clip -> Kokoro narrator.
   Only the user's own voice or one they may use; never a public figure.
3. Characters use Kokoro voices, remembered per series in `cast.json` (auto-picked: `af_bella`, `am_puck`, `bf_emma`, ...;
   set `"speed"` per character for personality).

## 2. Idea -> script (approval gate 1)

- Story types (pitch one of each on request): **Toys come alive** (when nobody looks), **Emotional moment** (family,
  friendship, a small heartwarming twist), **Funny skit** (setup, escalation, punchline), **Product / ad story** (the
  product appears naturally inside the story - a prop, the solution or the twist - never pasted on; one-line CTA at the end).
- Decide per story: dialogue-led (skits, come-alive) or narrator-led (emotional, ads). Say which.
- Script: 6-9 rows, 70-110 words (30-40 s). Character rows `NAME: line` (max ~10 words, natural speech); other rows are
  narration. One `*keyword*` per row. First row: the strangest or cutest image; last row: punchline or payoff.
- Suggest a look and say why, then let the user swap: `vinyl` (crisp designer toy: comedy, ads), `clay` (handmade,
  stop-motion on twos: warm, funny), `felt` (soft plush, on twos: bedtime, emotional, kids), `porcelain` (glossy painted
  ceramic, music-box world: nostalgic, gentle, seasonal).
- Recurring cast: keep each character's spec (`look`, `body="chibi"`, colours, accessory `hair|cap|bow|ears`, voice) in
  `CAST` and in `~/.shortvoice/cast/<series>.json`; reuse it so a series always looks and sounds the same.
- Show: script, length, shot table **row | set | who does what | camera**, look, caption style, music prompt. Wait.

## 3. Audio

```bash
$PY $S/audio/voice.py say script.txt audio --ref <profile> --cast cast.json --gap 0.35   [--engine kokoro ...]
$PY $S/audio/words.py audio && $PY $S/audio/talk.py audio
$PY $S/audio/music.py "<music prompt>" <duration+0.5> audio/music.wav &
$PY $S/cues.py . cues.json --cut "pop-small-in" --extra "<id>@<t>,..."
$PY $S/audio/mix.py audio --music audio/music.wav --cues cues.json --sfx sfxkit --dur <duration>
```

## 4. Models (optional, Sculta)

Most of a set is built in `story.js` from kit pieces. Use Sculta when a prop or set piece needs a real shape: a product,
an alarm clock, a teapot, a toy car, a lamp with a proper shade.
- Write `models/<name>.sculta` in the project folder (Z-up, metres; the side that faces the camera looks toward -y).
  Language: `.agents/skills/sculta/SKILL.md` in the repo, or `sculta spec`. Name every part; give each a `mat(...)`.
- Build: `python3 <repo>/engines/sculta/build.py .` -> `assets/models/<name>.glb` (Y-up) + `<name>.png` 4-view preview.
  A model that is not watertight fails: fix the script. Look at the preview before using it.
- Keep `metallic` low (0-0.3): there is no environment map in the render, so metal comes out nearly black.
- In the story: `const clock = await K.glb('assets/models/alarm_clock.glb', { height: 5 })` gives a Group standing on
  y = 0, centred, `height` units tall (a chibi figure is ~6). Part names survive: `clock.getObjectByName('bell_l')`.

## 5. Build the story (`story.js`, copy `night_shelf.js`)

- Exports: `LOOK`, `STEP` (12 for clay and felt = stop-motion on twos, else 0), `STAGE` (`{ bg, table: null }`),
  `CAPTION_STYLE`, `ACCENT`, `MUSIC`, `CAST`.
- `export async function build(K, F, scene, lines, T, talk, st)` returns `{ update(t), shots, cast }` (cast names =
  script speakers). `K` = `scripts/mini/kit.js` (materials, boxes, camera helpers, `K.glb`), `F` = `scripts/fig/figkit.js`,
  `st` = `{ renderer, scene, cam, key, hemi }` (`key` is the sun, `hemi` the sky light).
- Shots: `line`, `update(t, u)`, `camera(t, u)` -> `{ pos, look, fov, band, blur }` (`pos: K.orbit(target, dist, elev,
  azim)`, `look: K.v3(...)`), `subjects(t, u)` -> objects captions must avoid. Every shot's update runs each frame
  (u clamped) - guard changes with `if (u > 0)`. `update(t)` runs first every frame: reset positions, lights and props
  there, so any frame can be rendered on its own.
- Figures: `F.figure(look, 'chibi', { body, shoe }, { accessory: 'hair', seed })` (~6 units tall), `F.place(fig, x, y, z,
  facing)`, `F.pose` (stand wave point think shrug cheer sad sit talk hug dance fall run), `F.mixpose`, `F.addpose`,
  `F.walkpose` + `F.walkBob`, and **always** `F.face(fig, t, talk(name, t), seed, mood)` in `update` so they blink and talk.
- Sets: `F.shelf(scene)` + `F.books(scene, ...)` + `F.nightWindow(scene, ...)` + `F.lamp(scene, ...)` (shelf at night),
  `F.room(scene)`, `F.cyc(scene)`, `F.paw(scene)` (giant cat paw), `F.clock(scene, ...)`; boxes and props from `K`;
  Sculta models with `K.glb`. Lighting tells the time: weak cool sun + warm lamp for night, bright warm sun for morning
  (set `st.key.intensity` / `st.key.color` in a shot).
- Camera at figurine eye level: elevation 4-12 degrees, distance 18-30 for one or two figures, 40-60 for a wide;
  `band` 0.08-0.12 and `blur` 10-14 for the toy-photography tilt-shift. Speaker faces the camera or the listener
  (`facing` ±10-50 degrees).

## 6. Captions

Dialogue rows become **speech bubbles** (speaker-coloured, name tab, word-by-word pop, tail at the speaker's head, inside
the Shorts safe area). Narration rows use one of the 8 signature styles (`wipe` default here; `sticker` for kids and
cute, `focus` for gentle stories, `punch` for comedy beats). Narration never covers a figure.

## 7. Render (approval gate 2 = stills)

```bash
python3 <repo>/engines/sculta/build.py .                                    # only if models/*.sculta exist
node $S/render.mjs story.js . --times <mid-time of each row> --out stills  # stills
$PY $S/compose.py . sheet.jpg --sheet 7 --frames stills --style wipe       # look, fix, show, wait
node $S/render.mjs story.js . --pages 3                                    # all frames -> frames/
$PY $S/compose.py . out/<name>.mp4 --style wipe --accent 255,205,80
```
`render.mjs` serves the project folder at `/` (so `assets/models/*.glb` load) and three.js addons as `three/addons/...`.

Check stills: faces visible and lit (night scenes need the lamp), the speaker is in frame when their bubble shows, eyes
not hidden by hair or caps, nothing from other shots visible, bubbles point at the right head. After the final: loudness
~-14 LUFS and a 12-frame sheet. Deliver with one line.

## 8. Gotchas

- Pose angles: x swing (forward negative), y sideways (left limbs out negative), z twist; chibi arms are short - big
  poses (cheer, wave) read best.
- Mouths move only if `talk.json` exists (run `talk.py`) and `F.face` is called for that character every frame.
- Stop-motion looks (`STEP = 12`) hold each pose for 1/12 s on purpose (the harness rounds time down to the step).
- No GPU is needed: Chrome renders with SwiftShader (~1 s per frame per page; use `--pages` to go parallel).
- Sculta models: metallic surfaces render dark (no environment map); a model that is not watertight fails the build.
- Original characters only: no real people, brands, logos or copyrighted toys and characters (no look-alikes of
  existing collectible lines). For ads, the user's own product is fine.
