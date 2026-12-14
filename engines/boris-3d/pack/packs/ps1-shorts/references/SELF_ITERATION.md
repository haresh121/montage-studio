# Self-iteration: how a short gets from "renders" to "ships"

The engine makes it cheap to look at any frame, from any angle, at any time. Use that. The loop below is what took the original shorts from v1 (dark, slow, empty rooms, 4-7 s shots) to reference standard. Most of the fixes came from **looking**, not from the validator.

## 1. The loop
```
 write/edit scene.js
   └─> stills mid  ──> LOOK at contact.png ──> fix ─┐
   └─> qa          ──> read qa.md          ──> fix ─┤ repeat until all pass
   └─> preview     ──> strips on animated beats ──> fix ─┘
   └─> fresh-eyes review (independent) ──> fix ──> re-render ──> review the re-render
   └─> final (QA-gated) ──> review the MASTER ──> phone copy ──> report
```
Budget: expect 3-6 iterations per short. The first contact sheet of a new scene is always wrong somewhere (the starter scene needed 4 passes: blocked hero, back of head on the CRT close-up, an oversized triangle, a cropped walk, a seam at the backdrop edge, then 9 QA errors).

## 2. Stills: the first and fastest check
```bash
node render/render.mjs stills <slug> mid --cols 6 --sheet 0.5          # one frame per beat (mid-beat)
node render/render.mjs stills <slug> shots --cols 6 --sheet 0.4        # start / mid / end of every beat (catches transitions)
node render/render.mjs stills <slug> every0.5 --cols 10 --sheet 0.25   # dense scan
node render/render.mjs stills <slug> 7.4 --cam 1.2,1.6,2.5 --look 0,1.1,0 --fov 60 --dir debug   # god-camera: inspect a set
```
Open `out/<slug>/stills/contact.png` (and `s_###.png` at 3× for detail; `index.json` maps each image to its time and shot). **For each beat, read its caption and ask:**
1. **Literal:** is the noun or verb being said on screen *right now*? (If the VO says "ticket", is there a ticket?)
2. **Subject:** is it unblocked, uncropped, filling 40-80%, above the caption band (0.62 H), and clear of the bottom 20%?
3. **Readable:** is any text prop ≥ 3% of frame height and not under a caption?
4. **Alive:** does something move in this beat (pose, prop, camera push)? No dead frames.
5. **Hook:** does frame 1 read in 0.5 s, with action already happening?
6. **Payoff:** does the last beat show the literal punchline, not a generic shot?
7. **Set:** is the room dressed (no empty walls or floors), lit brightly, with no black holes at corridor ends?
8. **Continuity:** is the same character recognisable across sets (outfit vs wall colour, F-073)?

Mid-beat stills miss problems at beat starts and ends (F-062). Run `shots` mode before calling it done.

## 3. QA: the validator
```bash
node render/render.mjs qa <slug>          # out/<slug>/qa.md + qa.json; exit 1 on errors
```
| Code | Means | Usual fix |
|---|---|---|
| V-CLIP / V-INSIDE / V-UNDER | camera within `clearance` (12 cm) of geometry / inside a solid / below the floor | change `az`/`el`, a smaller shot size, or `clearance: 0.03, near: 0.01` for deliberate macro |
| V-OFFSCR / V-CROP / V-TINY | subject off-screen / < 80% in frame / too small | reframe; track moving subjects over the beat's real duration (compute it from `E.at`) |
| V-OCCL | subject hidden behind something | move the camera, hide the occluder in that beat, or `allow.occlusion` with a reason |
| V-SAFE | subject centre outside x 0.06-0.9, y 0.1-0.8 | recentre, or lead the move |
| V-FG | a non-subject hogs the frame at close range | move it, or `allow.foreground` for deliberate dirty framing |
| V-FEET / V-FLOAT / V-SINK | character or prop not on a support / floating / sunk | add a floor, `placeOn`, move at the clip speed, check the foot lock |
| V-ISECT | props interpenetrate (bbox) | `allowOverlap` for intended contact (a mug on a table) |
| V-JUMP | same-set cut with < 20° or < 0.6 m change | change the angle or distance, or make it an intentional `dissolve` |
| V-SHORT / V-WHIP | shot < 1.2 s (hand shots) / turn rate > 45°/s | merge beats / slow the move or `allow.fastPan` |
| V-DARK / V-HOT | mean luma too low / > 25% clipped | brighter look, or a lower emissive (blank white screens clip: give them content) |

**Errors block the final render.** Warnings: fix them, or declare them on the beat with `allow` and a comment. Never silence a whole category.

## 4. Preview + strips (motion)
```bash
node render/render.mjs video <slug> --preview                       # out/<slug>/preview.mp4 (fast H.264)
node render/render.mjs video <slug> --preview --from 9 --to 15      # just a section
ffmpeg -y -ss 9 -t 3 -i out/<slug>/preview.mp4 -vf "fps=4,scale=180:-1,tile=12x1" -frames:v 1 out/<slug>/strip_9s.png
```
Make a strip for every animated beat, gag and cut boundary. Check for:
- feet skating, pose pops at the cut (stale state for one frame: F-054), limbs through the body, snapping on loop wrap
- walk speed matching travel, a readable reaction timing (anticipation → hit → settle)
- a flash or dissolve landing on the word, and captions synced to the words

## 5. Fresh-eyes review (do not skip)
After your own loop passes, get an **independent** review. You review against what you *meant* to show, so you stop seeing what's actually there (F-062, F-073). If you can spawn a subagent, give it ONLY:
- the current contact sheets (`shots` mode) and strips, **regenerated from the current render** (stale strips once hid 10-15 minutes of fixes)
- `vo.txt` and the beat list (phrase → intended picture)
- this prompt:

> You are reviewing a 9:16 educational short before it ships. The quality bar is fast, PS1-style explainer shorts: bright, literal, character-driven, a hard cut every clause. For EVERY beat, say whether the frame literally shows what the narrator says at that moment, and list anything that reads wrong at phone size: hidden or cropped subjects, unreadable text, captions over key text, a character that reads as a different person, broken-looking bodies, empty or dark sets, a hook that doesn't read in half a second, a payoff that isn't shown literally, anything that contradicts the VO (counters, dates, numbers). Be blunt and specific (beat number, time, what's wrong, a suggested fix). Do not praise.

Fix everything it finds, re-render, **and review the re-render** (on the Backrooms batch the second review still found a set of problems the first had missed: F-073). Log anything new in FAILURES.

## 6. Final + delivery
```bash
node render/render.mjs video <slug>                       # out/<slug>/<slug>.mp4, 2160x3840, QA-gated
ffmpeg -y -i out/<slug>/<slug>.mp4 -vf scale=720:1280:flags=neighbor -c:v libx264 -crf 24 -preset slow -c:a aac -b:a 128k out/<slug>/<slug>_phone.mp4
ffprobe -v error -show_entries format=duration,size -of csv=p=0 out/<slug>/<slug>_phone.mp4   # must be < 30 MB
```
Review sheets **from the master itself** (extract frames from the final mp4, not from stills). Then report:
- the paths (master, phone copy)
- duration, words/s, shot count, median shot length (compare against 34 s / 3.44 w/s / 13 shots / 2.3 s)
- QA: errors and warnings, and why each remaining warning is intentional
- known imperfections, stated plainly

To measure your short with the same method used on the reference shorts: copy your master into a folder and run `node tools/analyze-ref.mjs <that-folder>` (scene-cut detection + whisper).

## 7. Versioning & the failure log
- Never overwrite: `topic` → `topic_v2`. Keep the old masters. A side-by-side (`ffmpeg ... hstack`) is the fastest way to show what improved.
- Every new failure gets an entry in `docs/FAILURES.md`: **symptom → cause → fix → where the fix lives → prevention** ([enforced] validator/engine default, [rule] documented rule, [partly] mitigated only). When a failure can be caught automatically, add a check to `engine/core/validate.js` or `render/render.mjs` (that's how V-FEET, the QA gate and the F-057 comment guard came to exist).

## 8. Pre-ship checklist
- [ ] Script lint passes, and the fact-check table is complete
- [ ] 3.2-3.6 words/s, first word < 0.1 s, whisper recovered every script word
- [ ] A cut every clause, median shot ≈ 2-3 s, no fades, frame 1 is busy
- [ ] Every beat is literal (§2.1), and the payoff shows the punchline
- [ ] 0 QA errors, and every warning is justified on its beat
- [ ] Strips checked on every animated beat and cut
- [ ] Fresh-eyes review done, fixes re-rendered, re-render reviewed
- [ ] Master reviewed from the mp4, and the phone copy is < 30 MB
- [ ] Asset licenses recorded, with no real brands, logos, covers or film characters
- [ ] New failures logged
