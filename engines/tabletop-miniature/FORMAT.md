---
name: tabletop-miniature-world
description: Makes a finished 9:16 Tabletop Miniature World short - a story told as a tiny toy diorama on a wooden desk with tilt-shift depth of field, tiny workers and real-size giant objects (how X is made, giant-hand rescue, history on a tabletop, tiny daily life). Built in code with Blender by default (background EEVEE renders, never touching the user's open file), three.js as fallback; voiceover cloned from the user's own 10-second clip with LuxTTS (Kokoro fallback), MusicGen music, captions in 8 signature styles kept off the subjects. Use for /tabletop-miniature-world or any miniature, tilt-shift, toy-world or tiny-workers video.
---

# Tabletop Miniature World

A story told as a toy world on a desk. Everything sits on a long wooden tabletop: plastic-toy workers in hard hats,
clay mounds, toy buildings, conveyors and machines, and now and then a real-size object (a pencil, a cup, a hand) that
towers over them. Strong shallow depth of field gives the tilt-shift "it's tiny" look. One shot per script line, hard cuts
on the line starts; every shot has its own slow camera move (glide down, track, push in, crane, orbit, pull back).

All geometry is built in code (Blender Python or three.js). No AI images, no stock. Working example: "How a pencil is
made" (35 s) - `scripts/blender/stories/pencil.py` (default) and `scripts/mini/stories/pencil.js` (fallback). Copy the
structure, never the sets.

## 0. Setup (silent, once per machine)

```bash
bash <skill>/scripts/setup.sh          # in the project folder; uses uv; ~/.shortvoice/venv + ~/.shortvoice/node + ./sfxkit
PY=~/.shortvoice/venv/bin/python; S=<skill>/scripts
```
Always install with `uv` (never plain pip). Then pick the render route, in this order (say which in one line):
1. **Blender here** - a `blender` binary on this machine (`command -v blender`, or `/Applications/Blender.app/Contents/MacOS/Blender`).
2. **Blender through the Blender connection** - an `execute_blender_code` tool is available (Blender on the user's computer).
3. **three.js fallback** - neither: headless Chrome renders `scripts/mini/` pages (needs Chrome/Chromium installed).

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

Write `story.py` for Blender (copy `blender/stories/pencil.py`) - or `story.js` for the fallback (copy
`mini/stories/pencil.js`). Both have the same shape:
- constants: `STAGE` (bg, table colour), `CAPTION_STYLE`, `ACCENT`, `MUSIC`.
- `build(lines, T)` makes every set once, side by side along x on the long desk (sets ~80 units apart), and returns
  `update(t)` (always-on motion: walking crews, smoke, conveyors) and `shots`: one per script line with
  `line`, `area`, optional `update(t, u)` (u = 0..1 through the shot), `camera(t, u)`, `subjects(t, u)`.
- The runner calls **every** shot's `update` each frame (past shots at u=1, future at u=0), so objects never leak between shots.
- Cameras: `cam(target, dist, elev, azim, fstop=...)` built on `orbit()`. For 9:16 keep sets compact in width and
  spread in depth; distance 35-60 for a set, up to ~110 for a reveal; elevation 35-65 degrees; f-stop 1.4 (very
  tiny) to 2.8 (gentle). Coordinates are three-style (x right, y up, z toward viewer) - `V()` converts in Blender.
- Kit props (`minikit.py` / `kit.js`): `worker` (+`anim_worker` walk/work/cheer), `mound`, `box`, `cyl_mesh`/`cyl`,
  `building`, `tree`, `kiln`, `smoke`, `conveyor`, `slat`, `pencil`, `hand` (+`curl`). Build new props from boxes,
  cylinders, spheres; keep the plastic-toy materials (`toy()`), bright primaries, soft clearcoat.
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

**Route 1 - Blender here**
```bash
B=blender   # or /Applications/Blender.app/Contents/MacOS/Blender
$B -b --factory-startup -P $S/blender/run.py -- story.py . --times <mid-time of each line, comma-separated> --out stills
$PY $S/compose.py . sheet.jpg --sheet 6 --frames stills --style sticker   # look, fix, show the user, wait
$B -b --factory-startup -P $S/blender/run.py -- story.py .                # all frames -> frames/ (~1.5-2 s/frame on Apple Silicon)
$PY $S/compose.py . out/<name>.mp4 --style sticker --accent 255,92,56
```
**Route 2 - Blender through the connection** (Blender on the user's computer). Never build in the user's open
session (it may hold their own project): always launch a separate `blender -b --factory-startup` process.
1. Pick a working folder on that computer (e.g. `~/Movies/TabletopShorts`); create it through `execute_blender_code`
   (`os.makedirs`) if needed, then ask access with `device_request_folder_access` (one request).
2. Copy `blender/minikit.py`, `blender/run.py` to `<folder>/_kit/`, and `story.py` + `audio/lines.json` to
   `<folder>/<name>/` with `device_commit_files` (stage them under the outputs folder first).
3. Start: run the code from `$PY $S/blender/mcp_payload.py start <folder>/<name> <folder>/_kit -- --times ... --out stills`
   through `execute_blender_code`; check with `mcp_payload.py status <folder>/<name>`. Stills take a few seconds.
4. Bring stills back with `device_stage_files`, run compose `--sheet`, show it, wait for approval.
5. Full render: `start` without `--times`; poll `status` every few minutes (a 35 s video is ~25-30 min). Then either
   `mcp_payload.py encode <folder>/<name> <their ffmpeg>` to make `clean.mp4` there and stage that one file plus
   `frames/subjects.json`, or stage frames in batches of 50. Compose with `--clean clean.mp4`.
6. Commit the final MP4 back to the folder and send it.
   No folder access possible? `mcp_payload.py launch` embeds every file in the code itself (bigger calls).

**Route 3 - three.js fallback**
```bash
node $S/render.mjs story.js . --times <...> --out stills --pages 1    # stills for approval
node $S/render.mjs story.js . --pages 2                               # all frames (~0.3-0.6 s/frame, uses Chrome)
$PY $S/compose.py . out/<name>.mp4 --style sticker
```

Check before showing anything: subjects in frame and not cut off, nothing from another shot leaking in, the giant object
reads as giant, the sharp strip lands on the action, captions off subjects and inside the safe area. After the final
render: `ffmpeg -i out.mp4 -af ebur128=peak=true -f null -` (~-14 LUFS, peak <= -1.5 dB) and a 12-frame sheet from the
MP4. Deliver with one line: size, length, route, voice, caption style.

## 7. Gotchas

- Blender depth of field treats units as metres; `aim()` scales the f-stop by `MINI` (0.012) so a cm-scale desk blurs
  like a macro lens. Raise `MINI` for less blur.
- Shots sit far apart on one long desk (the table is 2400 x 1200 centred at x=400); keep `area` values inside it.
- Hide props that belong to a later moment with `hide_render` (Blender) / `visible` (three.js) inside that shot's `update`.
- EEVEE samples default to 24 (`--samples 16` drafts faster).
- Workers placed on props clip through them - check the stills.
- The three.js route uses screen-position tilt-shift (a blur band), not true depth of field; it looks more stylised.
