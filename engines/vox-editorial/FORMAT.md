# Vox Editorial (format guide)

A researched explainer told the way Vox's Shorts do it: real archival pictures and newspapers placed on paper worlds,
every noun turned into a visual on the word that says it, nothing ever still, and one scene flowing into the next.
Drawn fully in code (`engine/vox.py`, cairo + OpenCV), with real images found by `research/images.py`.
Paths here are relative to this folder (`formats/vox-editorial`). `PY=~/.shortvoice/venv/bin/python`, `V=<this folder>`.

Working example: `examples/molasses/story.json` (the 1919 Boston Molasses Flood, desk look, 58 s, 10 shots).
Copy its structure, never its story.

## The five rules (from Vox's own breakdown — follow every one)

1. **Visualize everything.** Every number, place, date, person and event in the narration gets something on screen,
   landing on the word that says it (`"at": "word"`). If a line has a noun with no visual, the shot is not done.
2. **Motion design explains.** Use maps, newspapers, diagrams, cut-out photos, bar comparisons, arrows and circles to make
   the idea readable, not decoration. A number is a counting card; a comparison is two bars; a claim is a highlighted clipping.
3. **Constant motion.** Something new every ~2-3 s (`--check` flags gaps over 3.2 s). Cameras always drift (each shot
   has at least a slow push), items float, desk light moves, dust flickers.
4. **Seamless transitions.** Slide (paper sliding off the desk), zoom-through (push into a picture that becomes the next
   scene), match cut (an item lands exactly where the last one was), whip, flash on an impact beat. Hard cuts are rare.
5. **Layered backgrounds, never flat.** The dark look builds its background from topic images: greyscale, blacks lifted
   to dark grey, whites only a touch brighter, feathered together, then texture (dust, scratches) on top. Paper looks
   carry fibres, blind shadows, cork grain or engraving lines.

## The four looks (`"look"`)

| look | what it is | best for |
|---|---|---|
| `desk` | top-down grey paper desk, window-blind shadows drifting over it, prints with crisp shadows, torn photo strips, red paint splatter, archival scraps half off the edges (`"decor": [asset names]`) | disasters, history, "the day X happened" |
| `dark` | dark layered editorial: tinted topic images collaged as the background (`"bg": [2-3 asset names]`), dust, glowing cut-outs | politics, power, economics, serious explainers |
| `board` | cork evidence board: polaroids, pins, masking tape, red string, typewriter tags, red marker circles | mysteries, crime, conspiracies, "who did it" |
| `engraving` | cream engraving paper, halftone cut-outs, giant serif numerals, Vox-yellow disc behind a subject | science, ideas, biographies, numbers-heavy explainers |

Accent colour default Vox yellow `#f2c200`; marker red `#d3262b`; titles may use editorial blue `#2346c8`.

## Workflow (inside the umbrella flow)

### A. Research pictures (after the story is approved)
```bash
cd PROJ
$PY $V/research/images.py search "boston molasses disaster 1919"      # Commons + Openverse + Library of Congress + NASA
$PY $V/research/images.py news "molasses tank" --years 1919-1919       # Chronicling America newspaper pages (US, 1770-1963)
```
Each search prints numbered candidates with licences and saves a contact sheet `research/sheet_*.jpg`. **Read the
sheet and look** before choosing — pick pictures that show the exact noun of the line. Then:
```bash
$PY $V/research/images.py get c2 --name wreck              # downloads to assets/, records credit + licence in credits.json
$PY $V/research/images.py get URL --name x --credit "Photographer / Agency" --license "Editorial (press photo)" --page SOURCE_URL --title "..."
$PY $V/research/images.py cut tank                          # AI background removal (rembg isnet) -> assets/tank.cut.png
```
- Licences allowed by the user: public domain, CC0, CC BY, CC BY-SA, and news/press photos found with web search
  (download the image URL with `get URL`, always with `--credit`, `--license` and `--page`). Press photos are usually
  copyrighted: credits.json marks them so the creditsfile shows who owns them; tell the user in one line which ones are press.
- `ok` column `CHK` = NC/ND or unclear licence: avoid unless nothing else exists.
- If a server says "busy (429)" the tool waits and retries by itself. Never switch identities to get around a limit.
- **No usable picture for a beat?** Ask the user once, listing the beats: *Canva AI image* (only if the Canva connector is
  present: `generate-image`, then download it into `assets/` with `get URL --credit "Generated with Canva AI" --license "Canva"`)
  or *code-drawn* (the engine's own graphics: number cards, bars from `box`, `disc`, `pin`, `tag`, `splat`, arrows — or a small
  cairo/PIL drawing saved into `assets/`). Never present an AI image as a real archival photo: label it in the tag text or credits.
- Cut-outs: run `cut` on subjects that should stand alone (buildings, people, objects). Check fill in its output and look at
  the PNG; a bad cut becomes a `print` or `torn` photo instead.

### B. Write `story.json`
```json
{
 "title": "...", "look": "desk", "accent": "#f2c200", "marker": "#d3262b", "subs": "low",
 "decor": ["globe", "nyt"],             // desk/board: archival scraps half off the edges of every shot
 "bg": ["wreck", "globe", "eltrain"],   // dark: 2-3 topic images for the layered background
 "script": ["line one", "line two", "..."],   // exactly the narration, one line per row (numbers spelled out for TTS)
 "shots": [
  {"id": "open", "line": 0, "out": "slide", "focus": "itemId",
   "cam": [{"x": 540, "y": 900, "z": 1.0}, {"at": "word", "x": 540, "y": 1000, "z": 1.06}, {"x": 540, "y": 980, "z": 1.12}],
   "items": [ {"id": "p1", "type": "photo", "src": "wreck", "x": 540, "y": 560, "w": 900, "rot": -2, "at": "word"} ]}
 ]
}
```
**Timing.** A shot starts on its `line` (or on `"at"` inside the line for a mid-line cut) and lasts until the next shot.
Item `"at"`: a word heard inside the shot (`"blamed#2"` = 2nd time), `"+0.4"` seconds after shot start, or omitted
(= shot start). A shot may span several lines; words of later lines are found too. Before the voiceover exists, times
are estimated from the script (2.8 words/s) so style frames work.

**Board space.** 1080x1920 at zoom 1, centre (540, 960). Keep text inside x 120-960 and y 330-1300 (Shorts UI + the
subtitle at y 1390). Photo height = `w` x the image's aspect — big prints are tall; crop strips with `"crop": [x0,y0,x1,y1]`
(fractions). `--check` prints every item's board box, flags text overlaps, safe-area and subtitle clashes, dead air.

**Camera.** `cam` keys: first at shot start, last at shot end, middle keys need `"at"`. Mostly eased but never stops.
Pan down a tall board across one line (number at top, photo below) instead of cutting.

**Items** (all take `id, x, y, rot, at, enter, d` (depth, 1 = normal, <1 moves less), `tape: true`, `sfx: false`, `exit_at`):

Ids may repeat across shots (`ph`, `t`, `cap`...): the engine scopes a repeated id to its shot (`shot/id`) and
rewrites `focus`, `match`, `from`/`to`/`target` inside that shot to match; `--check` prints a note listing them.

| type | fields | Vox use |
|---|---|---|
| `photo` | `src, w, frame` print/polaroid/torn/cut/glow/none, `cut: true` (uses .cut.png), `treat` bw/halftone/sepia/duo/none, `label` (polaroid), `crop`, `highlight` | archival photo, cut-out subject |
| `news` | `src, w, crop, highlight: [[x0,y0,x1,y1] fractions], hl_at: [words]` | newspaper clipping with yellow highlighter on the headline |
| `quote` | `text, hl` (exact phrase), `hl_at, font` caslon/typewriter, `size, w` | typeset clipping of a key sentence, phrase highlighted on its word |
| `title` | `text, font` serif/serif-italic/typewriter/marker/sans/condensed, `size, color, maxw` | headline, wipes on |
| `date` | `big, small, size` | giant year + vertical yellow date label |
| `number` | `value` ("2,300,000", "35 MPH", "$628,000"), `label, size, font, color, count` (s) | counting number card |
| `tag` | `text, style` yellow/black/white/red, `font, size, vertical` | paper labels, typewriter tags, red stamps (`enter: slam`) |
| `circle` | `target` item or `x,y,rx,ry`, `off` | red marker circle drawn on the word |
| `arrow` | `from, to` (points or item ids), `bend` | hand-drawn arrow |
| `underline` / `scribble` | `x0, x1, y, tilt, width, color` | yellow highlighter swipe / pen signature |
| `cross` | `target` or `x,y,w,h` | strike out a wrong claim |
| `string` | `from, to, sag` | red string between pins (board) |
| `box` / `disc` | `w,h` / `r`, `color` | bars for comparisons, yellow disc behind a subject |
| `pin` | `label, color` | map pin with label (use on an archival map photo) |
| `splat`, `tape` | `w` | red paint splatter, masking tape |

Entrances (`enter`): `drop` (paper placed down, shadow settles) · `slide-l/-r/-u/-d` · `pop` · `slam` · `wipe` · `type`
(typewriter) · `draw` (strokes) · `fade` · `none`. Defaults suit each type.

Transitions (`out` on the outgoing shot): `slide` · `slide-up` · `zoom` (needs `focus`: the item to push into) ·
`match` (needs `"match": ["itemInThisShot", "itemInNextShot"]`) · `whip` · `flash` (impact beat) · `cut`.
Mix them; use zoom-through into a photo or clipping at least once, slide on desk looks, flash only on shocks.

### C. Check, style frames, approval gate
```bash
$PY $V/engine/vox.py PROJ --check      # fix every warning
$PY $V/engine/vox.py PROJ --frames     # PROJ/styleframes.jpg, one still per shot
```
Read `styleframes.jpg` yourself first (overlaps, empty areas, unreadable text, a noun without a visual), fix, then show
it to the user: **style frames approval gate** — wait for "go" or changes.

### D. Voice, music, render, deliver
Voice and words come before the final check (`audio/voice.wav`, `audio/lines.json`, `audio/words.json`) — see the
umbrella SKILL.md. Then:
```bash
$PY $V/engine/vox.py PROJ --cues                                  # audio/cues.json: paper, marker, typewriter, whoosh...
$PY $V/audio/mix.py PROJ/audio --music PROJ/audio/music.wav --cues PROJ/audio/cues.json --sfx PROJ/sfxkit
$PY $V/engine/vox.py PROJ                                         # PROJ/final.mp4 (clean.mp4 too)
$PY $V/engine/vox.py PROJ --thumb "THE DAY BOSTON DROWNED" --thumb-t 6.5
$PY $V/research/images.py --proj PROJ credits                     # PROJ/CREDITS.md
```
Speed: about 0.25-0.4 s per frame per core; a 55 s video is 5-8 minutes on 2 cores, ~2 minutes on a laptop.
Check 3 stills of the final (`ffmpeg -ss T -i final.mp4 -frames:v 1`) before handing over.
