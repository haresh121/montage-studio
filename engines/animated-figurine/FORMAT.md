---
name: animated-figurine-shorts
description: Makes a finished 9:16 animated figurine short - chibi collectible figurines that come alive on shelves, desks and tiny sets, in four looks (vinyl designer toy, clay stop-motion, felt plush, painted porcelain). For toys-come-alive stories, emotional moments, funny skits and product/ad stories, with a recurring cast. Built in code with Blender by default (background renders, never touching the user's open file), three.js fallback; narration cloned from the user's 10-second clip with LuxTTS (Kokoro fallback), character dialogue in Kokoro voices as speech bubbles with moving mouths, MusicGen music, 8 caption styles. Use for /animated-figurine-shorts or any figurine, toy, collectible or plush character short.
---

# Animated Figurine Shorts

Small collectible figurines - big heads, tiny bodies, blinking eyes, mouths that move with their voices - acting out a
short story on a shelf, a desk, a bed or a little set. The camera sits at figurine height with soft depth of field, so
they feel like real toys filmed up close. Character lines are speech bubbles pointing at whoever speaks; an optional
narrator uses the user's cloned voice. Everything is built in code - no AI images or video.

Working example: `scripts/blender/stories/night_shelf.py` ("Night shelf": two vinyl figurines wake up at night, a cat paw
arrives) and its fallback port `scripts/fig/stories/night_shelf.js`. Copy the structure, never the story or cast.

## 0. Setup (silent, once per machine)

```bash
bash <skill>/scripts/setup.sh          # in the project folder; uses uv: ~/.shortvoice/venv, ~/.shortvoice/node, ./sfxkit
PY=~/.shortvoice/venv/bin/python; S=<skill>/scripts
```
Always install with `uv`. Render route, in this order (say which in one line): **Blender here** (`blender` on PATH or
`/Applications/Blender.app/Contents/MacOS/Blender`) -> **Blender through the Blender connection** (section 6) ->
**Blender as a Python module** with `SHORTS_ENGINE=CYCLES` (no GPU: `uv venv --python 3.11 ~/.shortvoice/bpyenv && uv pip install --python ~/.shortvoice/bpyenv/bin/python bpy==4.2.0`; ~45 s/frame, stills only in practice)
-> **three.js fallback** (`node $S/render.mjs`, needs Chrome).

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

## 4. Build the story (`story.py`, copy `night_shelf.py`)

- Constants: `LOOK`, `STEP` (12 for clay and felt = stop-motion on twos, else 0), `STAGE` (`table=None`), `CAPTION_STYLE`,
  `ACCENT`, `MUSIC`, `CAST`.
- `build(lines, T, talk)` returns `update(t)`, `shots`, `cast` (names = script speakers). Shots: `line`, `update(t, u)`,
  `camera(t, u)` via `cam(target, dist, elev, azim, fstop=...)`, `subjects(t, u)`. Every shot's update runs each frame
  (u clamped) - guard changes with `if u > 0`.
- Figures: `F.figure(name, look, "chibi", colors=dict(body=..., shoe=...), accessory="hair")` (~6 units tall),
  `F.place_fig`, `F.pose` (stand wave point think shrug cheer sad sit talk hug dance fall run), `F.mixpose`, `F.addpose`,
  `F.walkpose` + `F.walk_bob`, and **always** `F.face(fig, t, talk(name, t), blink_seed, mood)` in `update` so they blink and talk.
- Sets: `F.shelf()` + `F.books()` + `F.night_window()` + `F.lamp()` (shelf at night), `F.room()`, `F.cyc()`, `F.paw()`
  (giant cat paw), `F.clock()`; props from `minikit`. Lighting tells the time: cool weak sun + warm lamp for night,
  bright warm sun for morning (change `bpy.data.objects["sun"].data` in a shot).
- Camera at figurine eye level: elevation 4-12 degrees, distance 18-30 for one or two figures, 40-60 for a wide;
  f-stop 1.6-2.2 for the toy-photography blur. Speaker faces the camera or the listener (`facing` ±10-50 degrees).

## 5. Captions

Dialogue rows become **speech bubbles** (speaker-coloured, name tab, word-by-word pop, tail at the speaker's head, inside
the Shorts safe area). Narration rows use one of the 8 signature styles (`wipe` default here; `sticker` for kids and
cute, `focus` for gentle stories, `punch` for comedy beats). Narration never covers a figure.

## 6. Render (approval gate 2 = stills)

Same commands as the stickman skill:
```bash
$B -b --factory-startup -P $S/blender/run.py -- story.py . --times <mid-time of each row> --out stills
$PY $S/compose.py . sheet.jpg --sheet 7 --frames stills --style wipe       # look, fix, show, wait
$B -b --factory-startup -P $S/blender/run.py -- story.py .                 # all frames
$PY $S/compose.py . out/<name>.mp4 --style wipe --accent 255,205,80
```
Blender through the connection: working folder with access, copy `scripts/blender/{minikit,figkit,run}.py` to
`<folder>/_kit/`, and `story.py` + `audio/lines.json` + `audio/talk.json` to `<folder>/<name>/`, then
`mcp_payload.py start / status / encode` through `execute_blender_code` (never inside the user's open session), stage
`clean.mp4` + `frames/subjects.json` back and run `compose.py . out.mp4 --clean clean.mp4 --frames frames`.
three.js fallback: port to `story.js` (copy `scripts/fig/stories/night_shelf.js`), `node $S/render.mjs story.js . ...`.

Check stills: faces visible and lit (night scenes need the lamp), the speaker is in frame when their bubble shows, eyes
not hidden by hair or caps, nothing from other shots visible, bubbles point at the right head. After the final: loudness
~-14 LUFS and a 12-frame sheet. Deliver with one line.

## 7. Gotchas

- Joint axes: X swing (forward negative), Y sideways (left limbs out negative), Z twist; chibi arms are short - big
  poses (cheer, wave) read best.
- Mouths move only if `talk.json` exists (run `talk.py`) and `F.face` is called for that character every frame.
- Stop-motion looks (`STEP = 12`) jitter slightly per step on purpose and render half the frames.
- EEVEE needs a GPU; without one use `SHORTS_ENGINE=CYCLES`.
- Original characters only: no real people, brands, logos or copyrighted toys and characters (no look-alikes of
  existing collectible lines). For ads, the user's own product is fine.
