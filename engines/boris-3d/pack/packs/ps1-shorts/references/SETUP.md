# Setup: from zero to a rendered short

## 1. Requirements
| Need | Why | Install |
|---|---|---|
| **Node 18+** (20+ recommended) | renderer, tools, dev server | nodejs.org |
| **ffmpeg + ffprobe** on PATH | encoding, contact sheets, strips, audio | Windows `winget install Gyan.FFmpeg` · macOS `brew install ffmpeg` · Linux `apt install ffmpeg` |
| **Chrome / Chromium / Edge** | headless WebGL2 renderer via puppeteer-core | any recent version; set `CHROME=` if it isn't auto-detected |
| A GPU | WebGL speed (a CPU works too, just slower) | `node render/render.mjs gpu` must print the real GPU |
| *Optional* **Python 3.9+ with numpy** | `tools/densify.py` (VO gap compression) | `pip install numpy` |
| *Optional* **whisper.cpp** + `ggml-large-v3-turbo.bin` | real word timing from your VO | see VOICE.md; point `WHISPER_DIR` at the folder |

Measured reference speed: RTX 5080 ≈ 54 frames/s end-to-end at 4K HEVC (an 89 s video renders in ~60 s). The CPU encoder (`ENCODER=cpu`) managed ~21 frames/s on a 540×960 preview.

## 2. Create a project
```bash
# from the unzipped skill folder
node scripts/new-project.mjs ../my-ps1-shorts
cd ../my-ps1-shorts
npm install
node tools/doctor.mjs
node render/render.mjs gpu
node render/render.mjs stills hello_ps1 mid --cols 4 --sheet 0.5
```
Open `out/hello_ps1/stills/contact.png`: you should see 8 frames (office, CRT, face, a triangle over a grid, SNAP, a walking mannequin, a waving mannequin, and the payoff). Then:
```bash
node render/render.mjs qa hello_ps1                 # expect 0 errors
node render/render.mjs video hello_ps1 --preview    # out/hello_ps1/preview.mp4
```

## 3. Environment variables
| Var | Default | Use |
|---|---|---|
| `CHROME` | auto-detected | path to chrome/chromium/msedge |
| `ENCODER` | `nvenc` (Windows), `videotoolbox` (macOS), `cpu` (Linux) | `cpu` = libx264 preview / libx265 final, works on any machine |
| `WHISPER_DIR` | `../whisper.cpp` next to the project | folder holding `build/bin/whisper-cli(.exe)` and `ggml-large-v3-turbo.bin` |
| `TTS_DOWNLOADS` | `~/Downloads` | where `ingest-vo <slug> latest` looks for the newest `tts-*.wav|mp3` |

If rendering on Linux/macOS gives a black frame or `scene init timeout`, the ANGLE backend is the usual cause. Try editing the `--use-angle=` flag in `render/render.mjs` (`gl`, `vulkan`, `metal`, `swiftshader`).

## 4. Project layout
| Path | What |
|---|---|
| `engine/engine.js` | runtime: loads a video module, builds sets and shots, renders frames, runs QA |
| `engine/core/material.js` | the PS1 shader `ps1({...})` + global uniforms `G` (supports SkinnedMesh) |
| `engine/core/post.js` | bloom, DOF, grade, shoulder, vignette, grain, dither/quantise, overlay; `LOOKS` presets |
| `engine/core/camera.js` | `Director`, shots, Catmull-Rom paths, easing, deterministic handheld |
| `engine/core/frame.js` | `frameFor` / `camFor`: shot-size framing solved from bounding boxes |
| `engine/core/set.js` | `Set`: scene + lights + fog + prop registry + `placeOn` |
| `engine/core/validate.js` | automated QA (V-codes) |
| `engine/core/tex.js` | procedural textures `T.*`, `T.draw`, `liveTex` |
| `engine/core/geo.js` | subdivided world-UV geometry, blob shadows, decals, height AO |
| `engine/core/text.js` | pixel fonts, short-form captions, bigText, callouts, typewriter |
| `engine/core/anim.js` | pure-function acting helpers: `poseSeq`, `react`, `alive`, `act` |
| `engine/core/motion.js` | mocap library loader + direction retargeting |
| `engine/assets/*.js` | the asset library (ASSETS.md) |
| `engine/assets/glbrig.js` | any rigged GLB → PS1 character driven by mocap |
| `engine/assets/rig.js` | FBX rig driver (Mixamo-style, for your own licensed FBX characters) |
| `render/render.mjs` | headless renderer: `stills`, `qa`, `video`, `gpu` |
| `render/serve.mjs` + `player.html` | interactive scrubbing player with a QA button |
| `tools/` | `doctor`, `new-video`, `lint-script`, `fake-words`, `ingest-vo`, `densify.py`, `analyze-ref`, `synth`, `mix` |
| `videos/_kit/` | shared sets: `v2kit` (office, voids, POV rig), Backrooms kit (`brkit`, `brsets`, `brliminal`, `brgame`) |
| `videos/hello_ps1/` | the starter video: copy it for every new short |
| `videos/_cliplab/` | mocap clip gallery for any GLB rig |
| `assets/anim/quaternius_ual/` | Quaternius Universal Animation Library (CC0): 46 mocap clips + mannequin |
| `out/<slug>/` | stills, qa.md, preview.mp4, the final master |

## 5. Command cheat-sheet
```bash
node tools/new-video.mjs <slug>                                  # scaffold videos/<slug>/
node tools/lint-script.mjs videos/<slug>/vo.txt                   # script standard
node tools/fake-words.mjs <slug>                                  # placeholder timing (no TTS yet)
python tools/densify.py videos/<slug>/vo_raw.mp3 videos/<slug>/vo_dense.wav
node tools/ingest-vo.mjs <slug> videos/<slug>/vo_dense.wav --lead 0.03
node render/render.mjs stills <slug> mid|shots|every2|3.5,7.2 [--cols 6 --sheet 0.5 --scale 3]
node render/render.mjs stills <slug> 4.2 --cam x,y,z --look x,y,z --fov 60 --dir debug
node render/render.mjs qa <slug> [--step 0.2]
node render/render.mjs video <slug> --preview [--from 10 --to 14]
node render/render.mjs video <slug>                               # final, QA-gated
node tools/analyze-ref.mjs <folder-of-reference-mp4s>             # measure pacing and cuts of a folder of videos (needs whisper)
```
The renderer refuses to run if a scene has code after an inline `//` comment on the same line (F-057). Pass `--force` only once you've checked the line.

## 6. Licensing of what ships
- The engine code, kits and docs are the original author's. Credit them when you share.
- `assets/anim/quaternius_ual/`: Quaternius, **CC0 1.0** (License.txt): free for commercial use, no attribution needed.
- Fonts (npm `@fontsource/*`): VT323, Silkscreen, Press Start 2P, all **SIL OFL**.
- Nothing else is bundled. Bring your own characters (Meshy/Tripo/Mixamo exports you have rights to) and record their licenses in `docs/ASSETS.md`.
