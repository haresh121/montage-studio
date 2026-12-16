---
name: stickman-figurine-stories
description: Makes a finished 9:16 Stickman Figurine story short - a 3D stick-figure figurine acting out a story in a studio, room or small world, in four looks (glossy toy plastic, wooden artist mannequin, flat 2.5D stickman, clay stop-motion). For "what happens if" thought experiments, relatable life skits, history and facts, mindset and lessons. Built in code: three.js in headless Chrome, with Sculta-modelled props and sets when a shape needs real modelling; narration cloned from the user's 10-second clip with LuxTTS (Kokoro fallback), character lines in Kokoro voices with speech bubbles, MusicGen music, 8 caption styles. Use for /stickman-figurine-stories or any 3D stickman / stick figure figurine story video.
---

# Stickman Figurine Stories

A jointed stick-figure figurine is the actor. One shot per script line, a slow camera move per shot, hard cuts on line
starts. Narration is the user's cloned voice; characters can speak short lines that appear as speech bubbles pointing at
their heads, with mouths that move to the audio. Everything is built in code - no AI images or video.

One route: **Sculta models** (optional, `models/*.sculta` -> `assets/models/*.glb`) -> **three.js story** (`story.js`) ->
`render.mjs` (headless Chrome) -> `compose.py` (captions, bubbles, audio).

Working example: `scripts/fig/stories/two_minutes.js` ("The two-minute trick", glossy stickman, studio cyc). Copy the
structure, never the story or sets.

## 0. Setup (silent, once per machine)

```bash
bash <skill>/scripts/setup.sh          # in the project folder; uses uv: ~/.shortvoice/venv, ~/.shortvoice/node, ./sfxkit
PY=~/.shortvoice/venv/bin/python; S=<skill>/scripts       # <repo> below = the montage-studio checkout (<skill>/../..)
```
Always install with `uv`. setup.sh installs three + puppeteer-core in `~/.shortvoice/node` (render.mjs also finds the
studio repo's `node_modules`) and reports the Sculta binary. Browser: `CHROME_PATH`, an installed Chrome/Chromium, else
the cached `chrome-headless-shell` (`npx hyperframes doctor` downloads one). Sculta: `sculta` on PATH,
`~/src/sculta/target/release/sculta`, or `npx -y sculta-3d` - only needed when the story has `models/*.sculta`.

## 1. Voice first - ask before anything else

1. `$PY $S/audio/voice.py profiles` -> ask **reuse saved voice "<name>" or record a new one?**
2. New: show the line from `$PY $S/audio/voice.py line`, ask for a clip of **at least 10 seconds**; check it with
   `$PY $S/audio/voice.py check <clip> --save <name>` and say exactly what to fix if it fails. No clip -> Kokoro narrator
   (`am_michael`, `af_heart`, `bm_george`, `bf_emma`). Only the user's own voice or one they may use; never a public figure.
3. Characters always use Kokoro voices, kept per series in `cast.json` (auto-picked and remembered).

## 2. Idea -> script (approval gate 1)

- Story types (pitch one of each on request): **What happens if...** (second person, survival or science),
  **Relatable life skit** (POV moments at work, school, home), **History & facts** (one true event or fact acted out),
  **Mindset / lessons** (a habit, money or psychology idea shown, not lectured).
- Decide per story: narration only (facts, history, what-if) or narration + character lines (skits, lessons). Say which.
- Non-fiction: web research first; only true facts, hedge disputes, no invented quotes. Advice stories: no medical,
  legal or financial claims dressed as fact.
- Script: 6-9 rows, 80-110 words (30-40 s). Character rows start `NAME:` (caps, e.g. `SAM: I'll start tomorrow.`), max
  ~10 words each; other rows are narration. One `*keyword*` per row.
- Suggest a look and say why, then let the user swap: `glossy` (clean, modern, explainers, what-if), `wood`
  (thoughtful, history, lessons), `flat` (2.5D, comedy, skits, fast facts), `clay` (warm, cosy, emotional; on twos).
- Show: script, length estimate, shot table **row | set | what the figure does | camera**, look, caption style, music
  prompt, sources. Wait for approval.
- Recurring cast: save the figure spec (look, colours, accessory, voice) in `~/.shortvoice/cast/<series>.json` and reuse it next episode.

## 3. Audio

```bash
$PY $S/audio/voice.py say script.txt audio --ref <profile> --cast cast.json --gap 0.4 --max-wps 3.0   [--engine kokoro --kokoro-voice am_michael]
$PY $S/audio/words.py audio && $PY $S/audio/talk.py audio            # word timing + mouth movement per speaker
$PY $S/audio/music.py "<music prompt>" <duration+0.5> audio/music.wav &
$PY $S/cues.py . cues.json --cut "click-snap-soft" --extra "<id>@<t>,..."
$PY $S/audio/mix.py audio --music audio/music.wav --cues cues.json --sfx sfxkit --dur <duration>
```

## 4. Build the story (`story.js`, copy `two_minutes.js`)

- Constants: `LOOK`, `STEP` (12 for clay = stop-motion on twos, else 0), `STAGE` (`table=None` - bring your own floor),
  `CAPTION_STYLE`, `ACCENT`, `MUSIC`.
- `build(K, F, scene, lines, T, talk)` (may be `async`, e.g. to await Sculta models) returns `{update(t), shots, cast}`;
  `cast` is `{SAM: figure}` - names match script speakers. Each shot: `line`, `update(t, u)`, `camera(t, u)` returning
  `{pos: K.orbit(target, dist, elev, azim), look: K.v3(...target), fov?, focus?, band?, blur?}` (tilt-shift: `band` = sharp
  strip, default 0.16; `blur` default 8, 0 for none), `subjects(t, u)` (objects captions must avoid).
  The harness calls **every** shot's update each frame (u clamped) and frames render in any order on parallel pages, so
  set state both ways (`obj.visible = u > 0`, positions from `u`), and guard per-shot changes with `if (u > 0)`.
- Figures (`scripts/fig/figkit.js`): `F.figure(look, 'stick', colors, {accessory, face, seed})`, `F.place(fig, x, y, z, facing_deg)`,
  `F.pose(fig, 'think' | dict, t)`, `F.mixpose(a, b, u)`, `F.addpose(a, b)`, `F.walkpose(t, speed, amp)` + `F.walkBob(fig, t)`,
  `F.sitY(fig, seatTop)` (root height for `sit`), `F.face(fig, t, talk(name, t))` (blink + mouth).
  Poses: stand wave point think shrug cheer sad sit talk hug dance fall run.
- Sets: `F.cyc(scene)` (photo studio, default), `F.room(scene)`, `F.shelf(scene)`, `F.books()`, `F.nightWindow()`, `F.lamp()`,
  `F.clock()` + `F.setClock()`, `F.block(w, h, d, color)` (bottom-origin box); props from `scripts/mini/kit.js` (`K.box`, `K.cyl`,
  `K.tree`, `K.building`...).
- Real shapes (a mug, a phone, a chair, a trophy) - model them in Sculta instead of stacking primitives: write
  `models/<name>.sculta` in the project folder (Z-up, metres, named parts, `mat(...)` colours; see `.agents/skills/sculta/SKILL.md`),
  build with `python3 <repo>/engines/sculta/build.py .` -> `assets/models/<name>.glb` + a 4-view `<name>.png` (check it;
  non-watertight models fail the build), then in the story `const mug = await K.glb('assets/models/mug.glb', {height: 3})`
  (sits on y = 0, centred; parts by name with `mug.getObjectByName('handle')`). Metal reads near-black without reflections, so
  `K.glb` caps metalness at 0.3; for real metal call `K.envLight(scene)` and pass `{maxMetal: null}`.
- Framing for 9:16: keep the action within ~20 units wide; distance 30-65, elevation 10-30 degrees. Figures are 10 units
  tall. Hide a prop until its shot (`prop.visible = u > 0` in that shot's update).
- Visual metaphors beat labels: a task is a heavy block, worry is a growing shadow, money is coins - never on-screen text.

## 5. Captions

Narration uses one of the 8 signature styles (`punch`, `wipe`, `slide`, `terminal`, `sticker`, `ring`, `focus`, `stack`
- the same library as the other video skills); suggest one per video. Character rows become **speech bubbles**:
speaker-coloured outline and name tab, words pop in as spoken, tail pointing at the speaker's head (anchors come from the
renderer), always inside the Shorts safe area. Narration never covers the figure or the subjects of a shot.

## 6. Render (approval gate 2 = stills)

```bash
python3 <repo>/engines/sculta/build.py .                                    # only if the story has models/*.sculta
node $S/render.mjs story.js . --times <mid-time of each row> --out stills --pages 1
$PY $S/compose.py . sheet.jpg --sheet 7 --frames stills --style punch       # look, fix, show the user, wait
node $S/render.mjs story.js .                                               # all frames (--pages 2 default; ~1 s/frame with software GL)
$PY $S/compose.py . out/<name>.mp4 --style punch --accent 255,196,0
```
Project folder: `story.js`, `audio/lines.json` (+ `audio/talk.json`, `audio/words.json`, `audio/mix.wav`), optional
`models/*.sculta` and `assets/`. Every file in it is served to the page at `/<path>`.

Check stills before showing: figure fully in frame and readable (not hidden behind props), poses read clearly, nothing
from another shot visible, bubbles point at the right head, captions off the figure. After the final: loudness
(`ffmpeg -i out.mp4 -af ebur128=peak=true -f null -`, ~-14 LUFS) and a 12-frame sheet. Deliver with one line.

## 7. Gotchas

- Joint axes (figkit): X = swing (forward is negative), Y = sideways (left limbs out negative), Z = twist; knees bend +X, elbows -X.
- `flat` heads are discs that face the camera (`F.billboard`, done by the runner); keep the camera roughly in front.
- Stop-motion (`STEP = 12`) quantises time to 12 poses/s, so frames repeat.
- Sculta scripts are Z-up; the GLB comes out Y-up, so a model stands upright in the story with no rotation.
- No Chrome found -> set `CHROME_PATH` or run `npx hyperframes doctor` once; three.js renders with software GL (SwiftShader) when there is no GPU.
- Never draw real people, logos, brands or copyrighted characters.
