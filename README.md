# montage-studio

A video studio Claude directs, where **every frame is built with code or comes from real footage** - no AI-generated
video or images. Inspired by OpenMontage's agent-as-director idea, rebuilt on HyperFrames, three.js + Sculta (3D modelling), Manim
and Python.

```
topic ─► research + fact sheet ─► proposal ─► script ─► scene plan + music plan ─► assets ─► voice/music/mix
      ─► style frames ─► render (HyperFrames) ─► review ─► MP4 + thumbnail + captions + credits
```
Approval gates at proposal, script, scene plan, style frames and final (see `DIRECTOR.md`).

## Install

| Machine | Command | Voice (Maya 2) | Music (Stable Audio 3) |
|---|---|---|---|
| Mac, Apple Silicon | `bash setup.sh` | mlx-audio, 4-bit | mlx-audio, 4-bit |
| Windows | `.\setup.ps1` | ONNX Runtime + DirectML (any GPU) | 4-bit ONNX |
| NVIDIA (Win/Linux) | setup adds CUDA | ONNX Runtime CUDA | 4-bit ONNX (CUDA) |
| CPU only | same | ONNX Runtime CPU (slow) | 4-bit ONNX, ~1x real time |

Needs ffmpeg and Node 20+ (setup installs them on Mac via Homebrew and on Windows via winget). Setup also builds [Sculta](https://github.com/wrong-nebula/sculta) (3D
modelling to GLB) when Rust is installed, otherwise models build through `npx sculta-3d`. Everything lands in `~/.montage-studio` (venv, models, voices, sound kit, `.env`).
Optional free stock keys in `~/.montage-studio/.env`: `PEXELS_API_KEY`, `PIXABAY_API_KEY`.

## Use with Claude
Install the skill in `skill/montage-studio/` (or say "use montage-studio"). Claude runs the flow in `DIRECTOR.md`.

## Use by hand
```bash
studio new myvid --pipeline explainer --profile shorts --lang en
# write myvid/project.json (docs/PROJECT.md)
studio check myvid && studio voice myvid && studio music-plan myvid && studio music myvid && studio mix myvid
studio frames myvid      # style frames
studio render myvid && studio review myvid && studio thumb myvid "*WHY* THE SKY IS BLUE"
```

## What's inside
- `studio/` - CLI and engine: timeline (`project.py`), audio (Maya 2 voice + cloning, word timing, scene-aware score,
  mix to -14 LUFS), research (Wikimedia, Openverse, Library of Congress, NASA, Chronicling America, Pexels, Pixabay,
  CC music, AI cut-outs, credits), compose (HyperFrames page, 29 block types, 12 caption styles, 30 flat icons, maps without GIS),
  render (three.js with Sculta models, Manim, footage with face tracking, Playwright screen capture), review.
- `pipelines/` - 21 pipelines (incl. tech-brief: flat paper tech news; build-up-3d: fix one problem at a time in a
  3D toy room); `styles/` - 10 looks; `engines/` - whole-video formats (Vox editorial, infinite zoom,
  tabletop miniature, stickman & animated figurines, case-file, Boris 3D with 14 styles); `fonts/` (incl. Noto Sans for
  9 Indian scripts); `data/maps/` (Natural Earth via world-atlas).

## Licences of parts
HyperFrames (Apache-2.0), GSAP (GreenSock standard licence, free), three.js (MIT), Maya 2 Native weights (Apache-2.0;
Mimi codec CC-BY-4.0), Stable Audio 3 (Stability AI Community Licence: free under $1M yearly revenue), MiniMax Music 3
(MiniMax-Music3 Community Licence: show "MiniMax-Music3", disclose AI-generated music), fonts (OFL / Apache),
Natural Earth (public domain), sound effects (@fastmotion/sfx, CC0). Pictures and music fetched for a video keep their
own licences; `CREDITS.md` lists them per video.
