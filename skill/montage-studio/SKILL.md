---
name: montage-studio
description: Code-built video studio (no AI-generated video) - research, script, scene plan, then renders finished videos with HyperFrames, three.js (Sculta 3D models), Manim, Python and real archive/stock footage. 21 pipelines - explainer, documentary, data story, maps and routes, kinetic type, maths (Manim), 3D cinematic, character stories, screen demos, flat-paper tech news briefs, 3D build-up explainers, talking-head cutdowns, clip factory, multi-language (English + 11 Indian languages), plus the Vox editorial, infinite zoom, tabletop miniature, stickman and figurine, case-file and Boris 3D formats. Maya 2 voice with cloning, scene-aware Stable Audio 3 / MiniMax / library music, word-timed captions, approval gates. Use for /montage-studio or any request to make a video, Short, explainer or documentary with code.
---

# montage-studio

The studio is a repo (`haresh121/montage-studio`) with a `studio` command. This skill finds or installs it, then
directs the work by its `DIRECTOR.md`.

## 1. Find the studio (silent)
- `studio doctor` works → use it. The repo is `$(dirname $(dirname $(readlink -f $(which studio))))` or `~/.montage-studio/repo`.
- Otherwise install once:
  - **Mac / Linux** (user's computer through the device shell, or a local terminal):
    `git clone https://github.com/haresh121/montage-studio ~/.montage-studio/repo && bash ~/.montage-studio/repo/setup.sh`
  - **Windows**: `git clone https://github.com/haresh121/montage-studio $HOME\.montage-studio\repo; & $HOME\.montage-studio\repo\setup.ps1`
  - **Cloud session**: attach the repo (add_repo haresh121/montage-studio), clone it, run `bash setup.sh`.
    Note: Maya 2's ONNX runtime code comes from its model repo; where running that is not allowed, use `--engine kokoro`
    for drafts and render the final voice on the user's machine.
- Setup picks the backends itself (Mac: mlx-audio 4-bit; Windows: ONNX Runtime + DirectML; NVIDIA: CUDA; else CPU)
  and benchmarks them (`studio doctor --bench`). The private repo needs the user's own GitHub login on that machine.

## 2. Direct
Read `DIRECTOR.md` in the repo and follow it exactly: voice (reuse / record) → topic + language + format →
deep research + fact sheet → **proposal gate** (best pipeline + 2 alternatives) → **script gate** (3 hooks, script,
title/description) → **scene plan gate** (project.json + music plan) → assets → voice + music + mix →
**style frames gate** → render + review → **final gate** with MP4, thumbnail, captions.srt, CREDITS.md.

Reference while building: `docs/PROJECT.md` (every field and block), `pipelines/*.yaml` (what each pipeline is for and
its craft rules), `styles/*.yaml` (looks), `engines/*/FORMAT.md` (whole-video formats).

## Rules that always apply
- Every frame is built in code or comes from real footage/pictures; never generate video or images with AI. If no real
  picture exists for a beat, ask: Canva AI illustration (labelled as such) or a code-drawn graphic.
- Clone only the user's own voice or one they have permission to use; never a public figure's.
- Facts from the fact sheet only; credit every picture, clip and track; flag press photos and MiniMax music
  ("AI-generated music" disclosure).
- 3D objects are modelled with Sculta (`models/*.sculta` -> GLB, strict watertight) and rendered in three.js; no Blender.
- Install with uv; keep the user's machine tidy (everything lives in ~/.montage-studio).
