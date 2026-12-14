# project.json reference

```json
{
  "title": "Why the sky is blue",
  "pipeline": "explainer",               // pipelines/*.yaml
  "profile": "shorts",                   // shorts | reels | tiktok | youtube | youtube4k | square | feed45 | linkedin | cinema
  "language": "en",                      // en hi te ta bn mr kn ml gu pa or as
  "style": "blueprint",                  // styles/*.yaml
  "script": ["line one", "line *two*"],  // spoken text, one row per line; *word* = emphasis (not spoken differently)
  "scenes": [ ... ],
  "captions": {"style": "auto"},         // auto (playbook) | punch karaoke slide terminal sticker focus stack vox plain off
  "music": {"source": "stable-audio", "base": "cinematic documentary score, piano and strings", "key": "D minor", "bpm": 90},
  "voice": {"voice": "Siddhant"},        // Maya 2 voice name, or use --profile NAME for a cloned voice
  "tail": 1.2                            // seconds after the last word
}
```

## Scene

```json
{"id": "s3", "line": 2, "at": "but",        // starts on script line 2 (optionally on a word inside it)
 "mood": "tense",                           // drives the score: calm curious mysterious tense dark dramatic sad hopeful
                                            //   triumphant playful upbeat epic shock
 "music": "keep",                           // optional: keep | change | crossfade | riser | hit | drop | layer
 "renderer": "html",                        // html | blender | threejs | manim | footage | screen
 "bg": {"layers": ["photo1", "scan2"]},     // or {"image": "x.jpg", "treat": "dark"} | {"video": "x.mp4"} | {"gradient": [a, b]}
                                            //   | {"color": "#111"}; plus "texture": paper grain film dark dust grid none
 "cam": {"from": [0, 0, 1.0], "to": [-2, 1, 1.1]},   // [x%, y%, zoom] slow move over the scene
 "caption": "bottom",                       // top | middle | bottom | off
 "out": "slide",                            // transition into the next scene
 "blocks": [ ... ]}
```

Renderer fields: blender `{"script": "scenes/s3.py", "fallback": "scenes/s3.js", "samples": 32, "every": 1}` ·
threejs `{"script": "scenes/s3.js"}` · manim `{"script": "scenes/s3.py", "class": "Name"}` ·
footage `{"src": "clip.mp4", "from": 12.0, "crop": "face|center|x,y,w,h", "zoom": 1.15, "speed": 1, "sync": false}` ·
screen `{"url": "...", "actions": [{"do": "click|type|scroll|hover|goto", "sel": "...", "text": "...", "y": 600, "wait": 0.8}]}`.

## Blocks

All: `type, id, x, y (centre, 0-1), w (0-1), h, at (word | "+1.2" | word#2), enter, dur, exit_at, rot, z, class, style`.
`enter`: fade rise drop pop slam zoom blur wipe wipe-u slide-l slide-r slide-u slide-d none.

| type | fields |
|---|---|
| title | text (`*accent*`), size, font (display body serif mono hand), color, class ("boxed") |
| text | text, size, font, color |
| kinetic | line (script index; default the scene's), size, font, enter - words appear as spoken |
| image | src, frame (none print polaroid torn round), treat (bw sepia dark), fit, kenburns, kb [[s,x%,y%],[s,x%,y%]], label |
| video | src, from, fit, h |
| number | value ("2,300,000", "35 MPH", "$4.2B"), label, size, count (s), color, font |
| chart | kind (bar hbar line lines pie), data [[label, value]], series {name: [[x, y]]}, colors, fmt "{} bn", title, xticks, ymin, draw |
| map | focus [countries], bbox [lon0, lat0, lon1, lat1], highlight [{name, at, color}], pins [{lon, lat, label, at}], route {points, at, dur, curve}, zoom {to [countries], at, dur}, detail 50m/110m |
| quote | text, hl (exact phrase), hl_at, source, font, card |
| list | items, ats (one word per item), size, enter |
| lowerthird | name, role |
| compare | sides [{src or text, label}, {...}], vs |
| callout | shape (ring box), label, x, y, w, h |
| shape | kind (circle underline arrow cross bracket), color, width, h, dur |
| code | text, cps, size |
| timeline | events [{year, label, at}], dur |
| box | color (any CSS, gradients too), h, enter |

Country names follow Natural Earth (`United States of America`, `United Kingdom`, `India`, `South Africa`...).
