---
name: infinite-zoom-story
description: Makes a finished 9:16 Infinite Zoom Story short - one unbroken zoom where each narration line lives in a scene hidden inside the last one (a drop holds a sky, the sky holds a sea...), optionally looping back to its first frame. Everything drawn in code (cairo vectors), voiceover cloned from the user's own 10-second clip with LuxTTS (Kokoro fallback), MusicGen music, word-timed captions in 8 signature styles placed off the subject. Use for /infinite-zoom-story or any request for an infinite zoom, zoom-in/zoom-out story, Droste or nested-scene short.
---

# Infinite Zoom Story

One shot that never cuts. Every script line is a layer; the next layer sits inside a *window* in the current one
(a raindrop, a hole in the clouds, an eye, a keyhole, a screen). The camera dives through each window exactly as
the next line starts. Zoom-out stories run the same chain backwards. A loop story's last layer holds the first one
again, so the video ends on its own first frame and replays without a seam.

Everything is drawn in code with cairo vectors, so every layer is sharp at any zoom. No AI images, no stock.
`scripts/zoom/stories/raindrop.py` is a complete working example (35 s, loop, zoom in). Copy its structure, never its scenes.

## 0. Setup (silent, once per machine)

```bash
bash <skill>/scripts/setup.sh          # run inside the project folder; uses uv, makes ~/.shortvoice/venv
PY=~/.shortvoice/venv/bin/python; S=<skill>/scripts
```
Always install with `uv` (never plain pip). `setup.sh` also unpacks the CC0 SFX kit to `./sfxkit`. Fonts ship in `<skill>/fonts` (SIL OFL).

## 1. Voice first - ask this before anything else

1. `$PY $S/audio/voice.py profiles`. If a profile exists, ask: **reuse the saved voice "<name>" or record a new one?**
2. New voice (or none saved): show the reading line from `$PY $S/audio/voice.py line` and ask for a clip of **at least 10 seconds**
   (quiet room, phone mic fine, any format). Say they can skip and use a stock voice instead.
3. Clip arrives: `$PY $S/audio/voice.py check <clip> --save <name>`. It needs >= 10 s of speech, not clipped, not too quiet.
   If it fails, say exactly why (from `problems`) and ask for another take.
4. Skipped or no clip: Kokoro backup voice. Offer `am_michael` (default male), `af_heart` (female), `bm_george` (British male), `bf_emma` (British female).
5. Only clone the user's own voice or a voice they have permission to use. Never clone a public figure.

LuxTTS facts that shape this: it paces badly with prompts over ~6 s, so `check` saves a clean 3-6 s window ending
on a pause (`<name>.prompt.wav`); `say` then checks every generated line with Whisper (words) and speaking rate and
regenerates lines that come out wrong. Profiles live in `~/.shortvoice/profiles/` on this machine only; a new cloud
session starts without them.

## 2. Idea -> plan

- Ask only what is missing: topic (or "give me ideas"), zoom direction if they care, **loop or not** (ask every time;
  default: loop when the story can come back to its start). Length default 30-40 s.
- Pitch on request: 4 ideas, one per family, each with its layer chain:
  *where things come from* (phone -> chip -> sand -> beach), *history backwards* (a coin -> the mint -> the king -> the mine),
  *science & scale* (skin -> cell -> DNA -> atom), *fiction / mystery* (each layer hides the next clue).
- Direction: zoom IN for "what's inside / where it came from / closer and closer"; zoom OUT for "the bigger picture /
  how small we are / reveal". Decide per story and say why in one line.
- Non-fiction: research with web searches first; only true facts and numbers, hedge what is disputed, no invented quotes.
- Look - suggest one per video (say why): `painted` (soft gradients, glow, grain: calm, wonder, nature, emotion),
  `flat` (clean bands, crisp: science, explainers, kids), `lowpoly` (faceted, bloom: tech, games, space).

## 3. Script (approval gate 1)

- 6-9 lines, 80-110 words for 30-40 s. One line = one layer, or two lines may share a layer (the camera drifts).
- Line 1 opens on the strangest or most curious image; the last line pays off. For a loop, write the last line so it leads
  straight back into the first ("...and a single raindrop." -> "This raindrop on your window...").
- Mark each line's key word with `*asterisks*` (caption keyword / accent). No AI phrasing: no "not X but Y", no forced
  lists of three, no one-line morals.
- Show: the script, word count and estimated length (~2.6 words/s calm, ~3 punchy), a table **line | layer | window
  (what holds the next layer) | what moves**, the look, the suggested caption style (section 5) with the reason, the
  music prompt, and sources for facts. Wait for approval or edits.

## 4. Build

```bash
$PY $S/audio/voice.py say script.txt audio --ref <profile>   [--engine kokoro --kokoro-voice am_michael]  --gap 0.5 --max-wps 2.8
$PY $S/audio/words.py audio                                              # -> audio/words.json
$PY $S/audio/music.py "<music prompt>" <duration+0.5> audio/music.wav &   # MusicGen small, one fresh bed per video (background)
```
`audio/lines.json` gives the real duration; aim 30-40 s (adjust `--gap` / `--max-wps`, or the script, if it misses).
Music prompt: genre, instruments, mood, tempo, "no vocals"; never an artist name. On Apple Silicon `music.py` uses MLX
(`mlx-audiocraft`), elsewhere transformers on CPU (~4-5 min for 35 s on 2 cores: start it early), and a code-made bed only if both fail.

Write `story.py` from `raindrop.py`: `build(lines, T)` returns `Story(layers, LINE_LAYERS, loop, look, accent)`, plus
`LOOK`, `CAPTION_STYLE`, `ACCENT`, `MUSIC`. Each `Layer(name, draw, window, over, focus)`:
- `draw(c, t)` paints in layer space (1080x1920 units) and **bleeds**: fill the whole `kit.BL` rect, scatter scenery past the edges.
- `Window(cx, cy, r=...)` (circle), `shape="rect"|"roundrect"` with `w, h`, or a custom `path` with explicit `s`. The next
  layer's whole frame is scaled by `s` into it. Keep `s` about 0.05-0.35 (smaller = faster dive). A window never moves.
- `over(c, t)` paints on top of the window (rims, gloss, frames, rain). Over-art must stay **outside** the next layer's
  mapped frame or the switch pops; ring it around the window edge.
- `focus=[boxes]`: things captions must not cover (the whale, a face). The window itself is avoided automatically.
- Anything that moves must arrive at the window before the dive (the example hides the whale's eye window under sea
  colour until the whale has surfaced).
- Loops: every animation must be periodic in `T` (use `2*pi*t/T` phases, `kit.rain(... cycles=n)`).
- Zoom out: `LINE_LAYERS` decreasing (e.g. `[3,2,1,0]`), layers still listed outer -> inner.
- Kit painters (`zoom/kit.py`): `sky glow disc blob cloud hills waves rain stars gloss fill_all`, all look-aware via `kit.LOOK`.
  Draw anything else directly with cairo (paths, curves, gradients); invent a set per story.

## 5. Captions

Eight signature styles (`scripts/captions/captions.py`); suggest one per video from the content, say why, let the user swap:

| # | id | Looks like | Suggest for |
|---|---|---|---|
| 1 | `punch` | heavy caps with a hard extruded shadow, each word punches in, active word in accent | high-energy facts, default |
| 2 | `wipe` | whole phrase waits dim, accent colour wipes through each word as it is said, glow | emotional / story |
| 3 | `slide` | caps with a colour box that springs word to word and stretches as it travels | explainers, lists |
| 4 | `terminal` | monospace typing at the speaking rate, block cursor, scanline strip | mystery, tech, secrets |
| 6 | `sticker` | phrase on a tilted die-cut sticker that slaps on, spoken word turns accent | cute, playful, kids, food |
| 7 | `ring` | words orbit a round window (drop, eye, planet); auto-falls back to punch when no round window fits | round-portal zoom stories |
| 8 | `focus` | serif italic lead-in + spaced caps keyword, racks from blur to sharp, underline grows | calm, beautiful, history |
| 9 | `stack` | small lead-in builds, the keyword slams in huge | one big word / number per beat |

Placement is automatic and never covers the subject: inside the Shorts safe area (top 288 px, bottom 422 px, right 130 px,
left 65 px clear), off every window/focus box, on the calmest area, and it stays put between chunks unless it must move.

## 6. Check, approve, render

```bash
$PY $S/render.py story.py audio - --check                  # window rules + seam pop test; fix until it passes
$PY $S/render.py story.py audio sheet.jpg --sheet 18 [--style focus]   # LOOK at it, then show it (approval gate 2)
$PY $S/render.py story.py audio cues.json --cues           # a soft whoosh on every dive
$PY $S/audio/mix.py audio --music audio/music.wav --cues cues.json --sfx sfxkit --dur <duration>
$PY $S/render.py story.py audio out/<name>.mp4 [--style ...]           # 1080x1920, 30 fps, H.264 + AAC
```
Before showing the sheet, look for: captions on a subject or cut off, a window that is visible before its moving thing
arrives, empty/flat stretches, layers that look alike, text past the safe area. Fix, re-sheet, then show it and wait.
After rendering: `ffmpeg -i out.mp4 -af ebur128=peak=true -f null -` (about -14 LUFS, peak <= -1.5 dB), a 12-frame sheet
from the MP4, and for loops compare the first and last frames. Deliver the MP4 with one line: size, length, voice, style.

## 7. Gotchas

- `--check` seam numbers above 4 mean over-art or a too-small window shape shows inside the next frame. Push rims outward or lower `s`.
- Bloom washes out bright layers: keep skies below pure white; `post.finish` blooms only above ~200.
- Ring captions need a round window between ~120 and 330 px radius on screen; otherwise that chunk uses punch.
- The first `voice.py` and `words.py` runs download LuxTTS, Kokoro and Whisper models (~1 GB total).
- Render speed is about 0.1-0.2 s per frame per core; a 35 s video takes ~2 min on 2 cores.
- Never draw real logos, brands, copyrighted characters or a real person's likeness in a layer.
