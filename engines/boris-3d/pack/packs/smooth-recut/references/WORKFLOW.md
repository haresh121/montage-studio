# Workflow - from raw clip to rendered MP4

Follow in order. Each step names its output. Do not start the next step without the output
of the previous one. Times assume a 30 fps timeline.

## 0. Read the doctrine
`editing-style.md`, then `API.md`. If the request contradicts a rule (e.g. "add a shake"),
say so once, then do what the user asks.

## 1. Create the project and stage the kit
```bash
HYPERFRAMES_SKIP_SKILLS=1 npx hyperframes init <project> --video "<clip>" --skip-transcribe --non-interactive --resolution landscape-4k
bash <kit>/scripts/bootstrap.sh <project>          # or: pwsh <kit>/scripts/bootstrap.ps1 <project>
```
Bootstrap copies `motion/`, `fonts/`, `vendor/`, `editing-style.md`, the skeleton and
appends the house-style block to `CLAUDE.md`/`AGENTS.md`. Use `--resolution landscape`
only when the source is under 4K; scale every pixel value in `LAYOUT.md` by 0.5.

Make a render copy with a keyframe every frame. **The original file is never modified.**
```bash
ffmpeg -y -i "<clip>" -c:v libx264 -preset fast -crf 18 -g 30 -keyint_min 30 -pix_fmt yuv420p -movflags +faststart -c:a aac -b:a 192k <project>/input-video.mp4
```
Output: project folder with `input-video.mp4`, `motion/`, `fonts/`, `vendor/`, `editing-style.md`.

## 2. Word-level transcript
```bash
bash <kit>/scripts/transcribe.sh <project>/input-video.mp4 <project>
```
Output: `<project>/transcript.json` as `[{start,end,text,words:[{w,s,e}]}]`. Read it fully.
Fix proper nouns in place. Keep timestamps.

## 3. Frame study → safe zone
Extract 6-8 stills across the clip and look at them:
```bash
for t in 1 10 20 30 40 50; do ffmpeg -y -v error -ss $t -i input-video.mp4 -frames:v 1 -vf scale=960:-1 study/f$t.jpg; done
```
Decide and write into `storyboard.json`:
- `safeZone`: the box the subject occupies (face + gestures). Nothing goes in it.
- `columns`: left and right x-ranges that are free; a chest/bottom band if free.
- `accent`: one palette color that matches the footage's light (warm lamps → orange,
  cool office → blue, neutral → blue).
No face (screen recording, B-roll)? Safe zone is whatever the viewer must read; columns
are the margins around it.

## 4. Storyboard
Copy `templates/storyboard-template.json`. One card per spoken thought. For each card:
- `start` = stressed word's start − 0.08 s. `end` = last word of the thought, or when the
  next card needs the space.
- `column`: left / right / chest.
- `content`: kicker (optional), headline (≤ 5 words per line, ≤ 2 lines), and any
  rows / pills / bars / bubbles / counter.
- `motion`: which helpers (`ramp`, `maskUp`, `cardIn`, `react`, `grow`, `count`) and the
  exit (`rampOut`, `cardOut`, `scaleAway`, slide).
- `zoom`: none, or `punchIn` scale (1.05-1.09) + origin, and where the `zoomOut` lands.
Pacing: ~5 s per card for dense scripts, 8-12 s for reflective; minimum 5 cards.
Plan **clean-footage moments** on purpose: personal lines, breaths, the beat before a
name. The frame being empty is part of the rhythm.
Output: `storyboard.json`.

## 5. Build `index.html`
Start from the staged `composition-skeleton.html`. Set `DURATION`. For each storyboard card,
add one `.scene.clip` with `data-start`/`data-duration` (pad ±0.05 s around the motion),
two nulls (`.n`) around the content, and content in `.col-l` / `.col-r`.
In the script, per card, in this order:
1. entrance helpers at their word times;
2. `S.drift` on the outer null for the hold;
3. optional `S.punchIn` / `S.zoomOut`;
4. exit helpers, timed so the **next** card's first entrance starts at the midpoint of
   this exit (`nextStart ≈ exitStart + 0.5 × exitDur`).
Use only `window.SMOOTH` helpers. No raw `gsap.to` with other eases. No `S.wiggle`.
Output: `index.html` that passes `npx hyperframes check` with 0 errors.

## 6. Verify with stills (never render-and-look)
```bash
npx hyperframes check
npx hyperframes snapshot . --at <t1,t2,...> --no-end
```
Snapshot every landing moment (card fully in), every mid-transition moment (exit ×
entrance overlap), every zoom peak. Read the contact sheets. Common fixes:
- text in the safe zone → move column or shrink type;
- card arrives before its first row → delay `cardIn` to ≈ 0.4 s before the row;
- sideways exit clipped → the element is in a `.mask`; masks already have 400 px side
  padding, so check the parent's `overflow`;
- text crowding the frame edge at zoom → move the zoom origin toward that column;
- two text blocks overlap in `check` → the layout sampler is right, fix it.
Re-snapshot after every fix. Go to 7 only with clean sheets.

## 7. Render and deliver
```bash
PRODUCER_BROWSER_GPU_MODE=hardware HF_DE_SINGLE_MIN_FRAMES=0 npx hyperframes render . -o output.mp4 --fps 30 --workers 8 --gpu
```
**Always pass `--workers N` (8 on a 20-core box) and `--gpu`.** Above ~900 frames the CLI
silently switches to a single-worker "drawElement streaming" capture that runs at 3-4 fps
and leaves CPU/GPU idle; `HF_DE_SINGLE_MIN_FRAMES=0` plus `--workers` forces parallel
screenshot capture (~60 fps at 1080p). Run long renders detached
(`nohup … > render.log 2>&1 &`) and poll the log.
Probe the output (`ffprobe`), confirm duration and audio, then deliver `output.mp4` with a
short table of cards and zooms. Keep `storyboard.json`, `transcript.json`, `index.html`.

## Iterating on feedback
- "too much" → halve the number (zoom scale, drift distance, stagger), never change the graph.
- "dull" → check overlap first (is anything resting?), then entrance distance, then add a
  punch-in on the stressed word.
- "messy" → look for a blur, a glow or a crossfade. Remove it.
- "covering me" → safe zone was measured wrong; re-do step 3.
