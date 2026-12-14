# Editorial Mind Reel - style guide & technique reference

## Look
- **Palette:** monochrome only. Paper `#d8d6d1`-`#e2dfd9`, ink `#1b1b1b` / `#3a3a3a`, dark pitch `#131313`, chalk `#ebe9e3` / `#b9b6b0`. A tiny warm tint (B channel ×0.95-0.975) keeps greys from looking digital.
- **Texture stack (bottom → top):** procedural paper/dark canvas → scene content → halftone dot overlay (`multiply`, 7px cell, ~0.3) → vignette → light leak (`soft-light`, drifting) → dust (dark specks on paper, light motes on dark) → HUD → film grain (4 noise frames cycled at 12 fps, `overlay`, ~0.12).
- **Halftone in shadows:** inside procedural shaders, darken pixels where a 45°-rotated dot grid hits and luminance < ~0.45. This is the signature "printed" feel. Apply it to hero assets (brain, player card), not the whole frame.

## Type system
| Role | Font | Use |
|---|---|---|
| Hero word | Archivo Black, uppercase, `-0.035em`, line-height 0.86 | the ONE keyword per phrase (FEET, MIND, VISION, SPACE, FIELD) at 200-262px |
| Spoken lead-in | Linux Libertine italic, 60-74px, `#3a3a3a` | every other word of the phrase, sits right above the hero word |
| Labels | Mono (DejaVu Sans Mono), uppercase, `0.14em` tracking, 19px | HUD, figure labels, callouts ("A · Frontal / *decisions*") |

Rule: show every spoken word, but only one hero word per phrase. The lead-in always lands first.

## HUD (the "magazine plate" layer)
- Top-left: issue mark `Nº 08` + series line. Top-right: running timecode (driven by an `onUpdate` proxy tween, deterministic) + series tag.
- Bottom-left: figure label per scene (`Fig. 01 - The Player` …), cross-faded. Bottom-right: format tag.
- Corner crop marks (SVG). HUD colour flips dark→light when the film goes dark.

## Procedural asset recipes (all seeded, no external images)
- **Noise:** integer hash → value noise → fbm. Seeded `rng()` (mulberry32) for placement. Never `Math.random`.
- **Brain (lateral view):** union of ellipses (cerebrum + temporal + occipital) + cerebellum ellipse + brainstem capsule, edge wobble from fbm. Gyri = domain-warped fbm → `1-|2·fract(n·7)-1|` ridge bands, plus a second finer band set. Fissures (lateral, central, parieto-occipital) as distance-to-segment grooves. Height = dome·55 + folds·16. Shade with finite-difference normals, Lambert + Blinn spec (pow 38), AO = blurred height − height. Render at 1.5× (1350×1050) for zoom-ins.
- **Eye:** sclera radial gradient + fbm mottling + recursive branching veins. Iris (separate canvas, moves independently): 60 integer-frequency sine fibres (seamless in angle), wavy collarette ring, noise-threshold crypts, contraction furrows, dark limbal ring, directional caustic. Pupil is its own div (dilates). Cornea gloss canvas stays fixed: a window reflection (rounded rect + cross bars) + secondary glint + edge darkening. Moving the iris under a fixed gloss sells the 3D rotation.
- **Player card:** floodlight bank (additive radial dots), light shafts, crowd bokeh, backlit silhouette (head/neck/body paths), striped jersey with blurred fold strokes, armband, edge light via `lighter` + shadowBlur strokes, halftone + grain pass. Octagon `clip-path` + offset outline polygon + torn tape strips. Deliberately a generic figure - never recreate a real person's likeness.
- **Volumetric cone:** per-pixel trapezoid with soft edges, falloff along length, fbm "smoke", brighter core; `screen` blend; motes inside the cone container so they rotate with it.
- **Pitch:** SVG boxes/arcs/centre circle, halfway line extended far off-canvas so rotation never shows an end.

## Motion vocabulary
- **Masked word reveal:** `.m{overflow:hidden}` > `i` tweened `yPercent 115→0`, `expo.out`, 0.4s, on the whisper word start. Hero words add `scaleY 1.3→1` (squash-in). Long hero words: per-character stagger 0.045s.
- **Exit:** opacity 0 + y −40 + blur 8px, 0.22s `power2.in`, a few frames before the next phrase.
- **Smear (speed words):** 3 ghost copies offset −60/−130/−210px collapsing to 0 with falling opacity in 0.28s.
- **Spread-in (vision / focus words):** per-letter `x: (k-mid)*70 → 0` with blur 10→0. Do NOT tween `letter-spacing` (lint: non-transform motion stutters).
- **Split reveal:** card halves driven by ONE proxy tween whose `onUpdate` sets both halves and the SVG line endpoints, so connectors stay glued.
- **Callouts:** dot pops (`back.out(3)`), polyline draws on via `strokeDashoffset`, label slides in; stagger 0.1s.
- **Saccades:** 4 very fast (0.07s) iris moves with slight `scaleX` squash for foreshortening.
- **Seams:**
  - *Zoom-through:* outgoing world `scale 1→2.6 + blur 22`, `power3.in`, 0.3s; incoming world `scale 0.45→1 + blur 22→0`, `expo.out`.
  - *Pupil dive:* centre the iris, then scale the eye world ×42 (`expo.in`, 0.36s) around the pupil centre → cut to a black overlay that fades off the next scene.
  - *Rack-in:* next scene opens with its hero element blurred 10px → sharp while the world zooms 1.6→2.85.
- **Pull-back reveal:** the camera scale 2.85→1 (`power3.inOut`, 1.35s) on the word that widens the idea ("entire field"), then populate (player markers pop with stagger, passes draw on, target pings).
- Never idle-wobble. Every move is tied to a word.

## Build + render
- `npx hyperframes check` - expect content_overlap/occlusion warnings from intentional layering; fix real lint errors only.
- `npx hyperframes snapshot --at <t,t,...>` and read the contact sheet before every render.
- `npx hyperframes render -o out.mp4`. Grain makes files big (~40 MB for 14s); lower grain opacity to shrink.

## Pitfalls learned
- `fromTo` sets its from-values immediately; add `immediateRender:false` on later fromTo's for the same element/prop, or text/flash layers appear at t=0.
- Masked words can peek out of their masks before their time → hide each text block with `tl.set(visibility)` until its reveal time.
- Don't tween `.clip` elements' visibility/opacity, and don't tween the root.
- Keep only one root composition HTML in the project folder (backups outside), or audio double-plays.
- Only bundle freely-licensed fonts (Archivo Black OFL, Linux Libertine OFL, DejaVu) - never system/Apple fonts.
