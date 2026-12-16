# Director's guide (for Claude)

Claude is the director: this repo gives tools, the stages below are the craft. No AI-generated video or images:
every frame is built with HyperFrames (HTML/GSAP), three.js (objects modelled with Sculta), Python (cairo/OpenCV), Manim, or real footage and
archive pictures. AI is used only for audio (Maya 2 voice, Stable Audio 3 / MiniMax music) and analysis (Whisper, face
detection, background removal).

`S=studio` (or `~/.montage-studio/venv/bin/studio`). Every command takes a project folder `PROJ`.

## The flow and its approval gates

1. **Voice** - `studio voice-profile list` → ask *reuse saved voice "<name>" or record a new one?* New: show
   `studio voice-profile line --lang <xx>`, ask for a clip of at least 10 s reading it, then
   `studio voice-profile add NAME CLIP --lang xx`. Only the user's own voice or one they may use; never a public figure.
2. **Topic and language** - ask the topic, the language (English or any of 11 Indian languages), the profile
   (Shorts 9:16 / YouTube 16:9 / square / 4:5), and whether to write the story (or use their script / notes).
3. **Research** (deep, every time) - 8-20 searches; read key pages; write `PROJ/factsheet.json`
   (`{"facts":[{claim, value, sources:[ids], note}], "sources":[{id,title,url}]}`). Disagreements noted, not hidden.
4. **Proposal** *(gate)* - best pipeline + 2 alternatives with one-line reasons (`studio pipelines`; read
   `pipelines/<name>.yaml`), the style playbook (`styles/*.yaml`), length, tone. Wait for a choice.
5. **Script** *(gate)* - 3 hook options, the script (one line per row, numbers as words for the voice, `*word*` for
   emphasis), title + description + hashtags. 45-60 s Shorts ≈ 125-165 words; long-form: chapters.
6. **Scene plan** *(gate)* - write `project.json` scenes (see docs/PROJECT.md): renderer, blocks with `at` words,
   transitions, `mood` per scene. Run `studio music-plan PROJ` and show the music sections with the scene plan
   (music changes only at story turns; edit `audio/music_plan.json` if the user wants changes). `studio check PROJ`.
7. **Assets** - real pictures: `studio research search "..."` (archives + Pexels/Pixabay), `studio research news "..."`,
   look at the contact sheet, `studio research get cN --name x`, `studio research cut x` for cut-outs. Stock video:
   `--src pexels_video,pixabay_video`. Nothing found for a beat → ask: Canva AI image (if connected) or code-drawn.
   Clips for non-HTML scenes: write `scenes/<id>.py|.js`, then `studio clips PROJ`.
8. **Voice + music** - `studio voice PROJ [--profile NAME]` (redo single lines with `--lines 3,5`),
   `studio music PROJ` (background: Stable Audio is ~1x real time on CPU), `studio mix PROJ`.
9. **Style frames** *(gate)* - `studio frames PROJ` → look at `styleframes.jpg` yourself first (overlaps, empty
   corners, unreadable text, a noun without a visual), fix, then show the user.
10. **Render + review** - `studio render PROJ`, `studio review PROJ` (fix every FIX), look at `renders/contact.jpg`,
    `studio thumb PROJ "*HOOK* TEXT"`, `studio research --proj PROJ credits`.
11. **Deliver** *(gate: final)* - `renders/final.mp4`, `renders/thumbnail.jpg`, `renders/captions.srt`, `CREDITS.md`,
    title/description. Say which voice and music source were used; flag any press photos and any MiniMax music
    ("AI-generated music" disclosure required by its licence).

## Craft rules (all pipelines)

- **Visualize everything**: every number, place, date, person gets a visual on the word that says it.
- **Constant motion**: something new every 2-3 s (lint flags > 3.5 s); cameras push slowly (`cam`), Ken Burns on stills.
- **Seamless transitions**: `out` = slide | slide-up | whip | zoom | push | flash | fade | cut; vary them, flash only on shocks.
- **Layered backgrounds** (`bg.layers`: 2-3 topic images tinted grey + dust) instead of flat colour for editorial looks.
- **Captions** never over the subject: scene `caption` = top | middle | bottom | off; style per playbook or `captions.style`.
- **Frame 0 is the thumbnail on social players**: the first scene's title or key image is on screen at `"at": "+0"`.
- **Safe areas** (Shorts): text inside x 0.08-0.92, y 0.15-0.62; captions at 0.70.
- **Honesty**: facts from the fact sheet; label code-drawn/AI illustrations; credit everything; no real logos,
  brands or copyrighted characters in generated art.
- 3D objects with real shapes are Sculta models (`models/<name>.sculta` -> `studio models PROJ` -> `assets/models/<name>.glb`),
  strict watertight; look at each model's `.png` preview before it goes into a scene. Never pass `--no-strict`.

## Two signature Shorts formats

**tech-brief** (style `flat-paper`, captions `build`). A dark opening with a glowing hero icon and the hook in white
condensed type plus an orange serif italic tail (`text` with `font: "italic"`), all on screen at frame 0 with captions off.
Then light paper: the narration builds at the top-left, one huge orange halftone word per beat
(`title` class `condensed halftone`), flat sticker icons on every noun, `window` cards whose rows land on words,
`race` bars for speed claims, `fly` arcs for transfers, a `cursor` for clicks, a closing question.

**build-up-3d** (style `toy-room`, captions `bubbly`). One three.js script for the whole video (parts that need exact shapes modelled with Sculta), built with
`engines/threejs/kit3d.js` (room, toy materials, propellers, motors, air particles, orbit camera). Project `cues` map
part names to spoken words; the script compares them with `T = ctx.t0 + t`, so parts pop in on their words and stay.
Put every labelled part in `ctx.anchors`; `label`, `force`, `gauge`, `readout` and `mark` blocks with `anchor` follow
the model on screen. A `checklist` top-left gains a tick per part. Arc: everyday object → "would it ...?" → no, force
arrows show why → fix one problem per scene → finished machine moving → question for the comments.
Run `studio clips` before `render`: the anchors come from the clips.

## Languages

`studio localize PROJ --lang hi` copies a finished project; translate `script` line by line (same count) and on-screen
text; `at` words become the translated words; then voice → music → mix → render. Maya 2 speaks en, hi, te, ta, bn, mr,
kn, ml, gu, pa, or, as. Captions shape every script in the browser (Noto Sans fonts are bundled).

## Engines (whole-video formats from the earlier skills)

Vox editorial, infinite zoom, tabletop miniature, stickman figurine, animated figurine, case-file story, Boris 3D
(14 styles): read `engines/<name>/FORMAT.md` (Boris: `engines/boris-3d/skills/boris-3d/FORMAT.md`). For their audio
use `studio voice / music / mix` on the same project folder.
