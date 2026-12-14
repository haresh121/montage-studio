# PS1 Style Guide

The look this engine produces, why each ingredient exists, and the numbers that make it work. Calibrated against `refs/1.webp` (diner), `refs/2.webp` (microwave), `refs/3.png` (3 a.m. bar), `refs/4.webp` (forest). Lab scenes: `videos/lab_diner`, `videos/lab_props`.

## 1. The five hardware signatures (non-negotiable)
| Signature | Real cause on PS1 | Engine implementation | Default |
|---|---|---|---|
| **Vertex snap / wobble** | GPU takes integer screen coords, no sub-pixel | `material.js` snaps clip-space XY to the internal pixel grid | `uSnap=1` (1 px); `snapMul` per material for demos |
| **Affine texture warp** | UVs interpolated linearly in screen space | varying `uv*w, w` then divide in fragment = screen-linear | props `affine 0.7`, floors/walls `0.35-0.4` (F-001) |
| **Gouraud vertex lighting** | lighting computed per vertex by GTE | all lights evaluated in the vertex shader, wrap 0.35 | max 8 point + 2 dir lights / frame |
| **15-bit colour + ordered dither** | 5:5:5 framebuffer, dither enabled | Bayer 4×4 then quantise to 5 bits in the composite | `bits 5, dither 1` |
| **Low-res nearest textures** | 256×256 VRAM pages, 4/8-bit CLUTs | canvas-painted 16-128 px textures, posterised to 5 bits, `NearestFilter`, no mips | ~64 texels/m (F-002) |

Plus **per-vertex fog** (the draw-distance hider) and a **low internal resolution**: 360×640 for 9:16, upscaled ×6 nearest to 2160×3840 on output.

## 2. What we add on top (the "memory" of PS1, not the spec)
These make the frame look the way people *remember* it on a CRT and in the references:
- **Bloom** at quarter res (threshold ~0.55-0.72). Emissives such as screens, troffers and flames must glow.
- **Highlight shoulder** (0.72) so lit surfaces keep texture (F-007).
- **Vignette** 0.35-0.6, **grain** ~0.035 (seeded by frame).
- **Blob shadows** under every grounded prop (`geo.blobShadow`, flat core `inner≥0.35`). PS1 games had no shadow maps; blobs are period-correct and ground props instantly. Use `geo.decal()` for anything coplanar (F-004).
- **Height AO** via vertex colours (`geo.heightAO`) on anything that touches the floor.
- **DOF** is a modern cheat. Use it sparingly for macro and "hero" shots only (range ≥ subject size).

## 3. Lighting rules
1. **Two-temperature rule** (F-029): every set has one cool and one warm source (e.g. CRT blue vs desk-lamp orange; sodium streetlight vs overcast fog).
2. **Key lights near-white** (saturation < 0.15). Colour identity comes from ambient/hemi, fog colour and the grade (`gain`/`lift`) (F-005).
3. **Every light is motivated**: it sits inside or next to a visible emissive (troffer, lamp bulb, screen, flame, window). No floating fill without a source, except soft ambient.
4. Point light `range` should just reach the surfaces it's meant to light. Oversized ranges flatten Gouraud falloff.
5. Emissive surfaces use `emFog 0.8-1` so they punch through fog like real light sources.

## 4. Palette & grade per mood
| Mood | Fog | Ambient | Grade | Example set |
|---|---|---|---|---|
| Liminal fluorescent | `#1a2a24` 4→22 m | green-grey | gain `[.92,1.06,1]`, lift green | diner |
| Night bedroom | `#07070a` 3→9 m | near black | gain `[1,.98,1.04]` | bedroom |
| Warm interior | `#0c0a08` | brown | gain `[1.04,1,.94]` | bar, corridor |
| Overcast fog town | `#9a9890` 2→22 m | grey | saturation 0.6 | fogtown |
| Tech void | `#05040a` | violet | bloom 0.7 | void |

## 5. Texel density & textures
- Target **~64 texels per metre**. Small props (chips, cans) may go to 256-512 texels/m because they are shot macro.
- Always `posterize 5` (matches 15-bit). Keep alpha binary (cut-out). Blobs are the only soft alpha.
- No photo textures. Everything procedural via `engine/core/tex.js` (`T.*`) or `T.draw(key,w,h,fn)`.
- **Brands are fictional** (`PULSE` cola, `Meridia` lager, `Harbor` cigarettes). Never reproduce real logos, and never show real game covers. Name real games in narration or captions only.

## 6. Text
- All 2D text is drawn at internal res and alpha-thresholded, so it comes out as hard pixels.
- Fonts: **VT323** (captions/body, 16/20/24/32), **Silkscreen** (tiny HUD), **Press Start 2P** (titles, 8/16), **Times** serif for diegetic timestamps (the "3:00 a.m." look).
- Captions live at `y = 0.70 H`, centred, max width `W−40`, black 1 px outline. Keep subjects above 0.62 H or below 0.8 H when a caption is up.
- Callouts (`text.callout`) anchor to real 3D points with a stepped 1 px leader. Never place labels at fixed screen positions over moving 3D content (F-023).

## 7. Assets
- Metres, +Y up, origin at the bottom-centre contact point, fronts face +Z. Builders return named `THREE.Group`s.
- Subdivide (`maxEdge 0.5`, 0.35 for hero floors).
- Model real detail on hero-visible faces: panels, handles, reveals. No flat black "holes" (F-022).
- Register props with `set.prop()` and place them with `set.placeOn(obj, x, z, {surfaces})` at their FINAL position (F-028).
