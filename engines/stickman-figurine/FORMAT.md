---
name: stickman-figurine-stories
description: Makes a finished 9:16 Stickman Figurine story short - a 3D stick-figure figurine acting out a story in a studio, room or small world, in four looks (glossy toy plastic, wooden artist mannequin, flat 2.5D stickman, clay stop-motion). For "what happens if" thought experiments, relatable life skits, history and facts, mindset and lessons. Built in code with Blender by default (background renders, never touching the user's open file), three.js fallback; narration cloned from the user's 10-second clip with LuxTTS (Kokoro fallback), character lines in Kokoro voices with speech bubbles, MusicGen music, 8 caption styles. Use for /stickman-figurine-stories or any 3D stickman / stick figure figurine story video.
---

# Stickman Figurine Stories

A jointed stick-figure figurine is the actor. One shot per script line, a slow camera move per shot, hard cuts on line
starts. Narration is the user's cloned voice; characters can speak short lines that appear as speech bubbles pointing at
their heads, with mouths that move to the audio. Everything is built in code - no AI images or video.

Working example: `scripts/blender/stories/two_minutes.py` ("The two-minute trick", glossy stickman, studio cyc) and its
fallback port `scripts/fig/stories/two_minutes.js`. Copy the structure, never the story or sets.

## 0. Setup (silent, once per machine)

```bash
bash <skill>/scripts/setup.sh          # in the project folder; uses uv: ~/.shortvoice/venv, ~/.shortvoice/node, ./sfxkit
PY=~/.shortvoice/venv/bin/python; S=<skill>/scripts
```
Always install with `uv`. Pick the render route, in this order, and say which in one line:
1. **Blender here** - `blender` on PATH or `/Applications/Blender.app/Contents/MacOS/Blender`.
2. **Blender through the Blender connection** (`execute_blender_code` on the user's computer) - see section 6.
3. **Blender as a Python module** (no GPU, e.g. a cloud box): `uv venv --python 3.11 ~/.shortvoice/bpyenv && uv pip install --python ~/.shortvoice/bpyenv/bin/python bpy==4.2.0`, run `run.py` with that python and `SHORTS_ENGINE=CYCLES` (slow: ~45 s/frame on 2 cores - fine for stills, heavy for a full video).
4. **three.js fallback** - `node $S/render.mjs` with Chrome installed.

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

## 4. Build the story (`story.py`, copy `two_minutes.py`)

- Constants: `LOOK`, `STEP` (12 for clay = stop-motion on twos, else 0), `STAGE` (`table=None` - bring your own floor),
  `CAPTION_STYLE`, `ACCENT`, `MUSIC`.
- `build(lines, T, talk)` returns `update(t)`, `shots`, `cast` (`{"SAM": figure_root}` - names match script speakers).
  Each shot: `line`, `update(t, u)`, `camera(t, u)` via `cam(target, dist, elev, azim, fstop=...)`, `subjects(t, u)`.
  The runner calls **every** shot's update each frame (u clamped), so state never leaks; guard per-shot changes with `if u > 0`.
- Figures (`figkit.py`): `F.figure(name, look, "stick", colors=..., accessory=None)`, `F.place_fig(fig, x, y, z, facing_deg)`,
  `F.pose(fig, "think" | dict, t)`, `F.mixpose(a, b, u)`, `F.addpose(a, b)`, `F.walkpose(t, speed, amp)` + `F.walk_bob`,
  `F.face(fig, t, talk(name, t))` (blink + mouth). Poses: stand wave point think shrug cheer sad sit talk hug dance fall run.
- Sets: `F.cyc()` (photo studio, default), `F.room()`, `F.shelf()`, `F.books()`, `F.night_window()`, `F.lamp()`,
  `F.clock()` + `F.set_clock()`; props from `minikit` (`K.box`, `K.cyl_mesh`, `K.sphere_mesh`, `K.tree`, `K.building`...).
- Framing for 9:16: keep the action within ~20 units wide; distance 30-65, elevation 10-30 degrees, f-stop 4 default
  (2 for a soft background). Figures are 10 units tall. Hide a prop until its shot (`hide_render` in that shot's update).
- Visual metaphors beat labels: a task is a heavy block, worry is a growing shadow, money is coins - never on-screen text.

## 5. Captions

Narration uses one of the 8 signature styles (`punch`, `wipe`, `slide`, `terminal`, `sticker`, `ring`, `focus`, `stack`
- the same library as the other video skills); suggest one per video. Character rows become **speech bubbles**:
speaker-coloured outline and name tab, words pop in as spoken, tail pointing at the speaker's head (anchors come from the
renderer), always inside the Shorts safe area. Narration never covers the figure or the subjects of a shot.

## 6. Render (approval gate 2 = stills)

**Blender here**
```bash
$B -b --factory-startup -P $S/blender/run.py -- story.py . --times <mid-time of each row> --out stills
$PY $S/compose.py . sheet.jpg --sheet 7 --frames stills --style punch       # look, fix, show the user, wait
$B -b --factory-startup -P $S/blender/run.py -- story.py .                  # all frames (~2 s/frame EEVEE on Apple Silicon)
$PY $S/compose.py . out/<name>.mp4 --style punch --accent 255,196,0
```
**Blender through the connection** (Blender on the user's computer; never build inside their open session): ask for
access to a working folder (e.g. `~/Movies/Shorts`), copy `scripts/blender/{minikit,figkit,run}.py` to `<folder>/_kit/`
and `story.py`, `audio/lines.json`, `audio/talk.json` to `<folder>/<name>/` (device commit), then run the code from
`$PY $S/blender/mcp_payload.py start <folder>/<name> <folder>/_kit -- --times ... --out stills` through `execute_blender_code`;
poll with `mcp_payload.py status`; stage stills back; after approval start without `--times`, poll, `mcp_payload.py encode`
(their ffmpeg) -> stage `clean.mp4` + `frames/subjects.json` -> `compose.py . out.mp4 --clean clean.mp4 --frames frames`.
If no folder access is possible, `mcp_payload.py launch` embeds every file in the code itself.
**three.js fallback**: port the story to `story.js` (copy `scripts/fig/stories/two_minutes.js`, same shape: `build(K, F, scene, lines, T, talk)`), then
`node $S/render.mjs story.js . --times ... --out stills --pages 1` and `node $S/render.mjs story.js .`; compose as above.

Check stills before showing: figure fully in frame and readable (not hidden behind props), poses read clearly, nothing
from another shot visible, bubbles point at the right head, captions off the figure. After the final: loudness
(`ffmpeg -i out.mp4 -af ebur128=peak=true -f null -`, ~-14 LUFS) and a 12-frame sheet. Deliver with one line.

## 7. Gotchas

- Joint axes (figkit): X = swing (forward is negative), Y = sideways (left limbs out negative), Z = twist; knees bend +X, elbows -X.
- `flat` heads are discs that face the camera (`F.billboard`, done by the runner); keep the camera roughly in front.
- Stop-motion (`STEP = 12`) renders 12 poses/s with a tiny jitter and repeats frames - half the render time.
- EEVEE needs a GPU; without one set `SHORTS_ENGINE=CYCLES` (and `SHORTS_SAMPLES`, default 24).
- Never draw real people, logos, brands or copyrighted characters.
