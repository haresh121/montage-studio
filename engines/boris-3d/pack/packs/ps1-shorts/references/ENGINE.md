# Engine & Pipeline

## Frame lifecycle (`Engine.renderAt(t)`)
1. `director.shotAt(t)` → shot → set.
2. `director.apply(shot, t, cam)`: spline position/look, ease, FOV/roll, deterministic handheld.
3. `hooks.update(t, info)` - the video decides state (visibility, demo toggles, what screens show).
4. `set.update(t, info)` - the set renders that state (live screens, flicker, spinning parts). *Order matters (F-008).*
5. Camera re-applied (updaters may move look targets) and debug `camOverride` applied.
6. `set.apply(cam)` writes ambient/hemi/fog and the **8 most relevant point lights** (ranked by distance-to-camera minus range) into the global uniforms `G`.
7. Post params = `DEFAULT_POST` ← `set.post` ← `shot.post(u, lt)` ← `hooks.post(t, info)`.
8. `hooks.overlay(ctx, t, info)` draws 2D onto the internal-res overlay canvas.
9. `Post.render`: scene → [DOF] → bloom → composite (grade, shoulder, vignette, grain, fade, dither+quantise, overlay).

Everything is a pure function of `t` (F-003). Frames can be rendered in any order, which is why QA, stills and video all agree.

## Video module contract
```js
export default {
  meta: { title, fps: 30, res: [360, 640], snap: 1, audio: 'vo.wav' },
  async build(E) {        // E = { THREE, ps1, T, geo, text, prng, EASE, moves, set(), shot(), W, H, words, ... }
    const S = E.set('name', { fog, ambient, hemi, post, near, far });
    ... build geometry, S.prop(), S.placeOn(), S.point(), S.dir(), S.onUpdate() ...
    E.shot({ ... });
    return { update, post, overlay, audio };   // all optional
  },
};
```

## Render pipeline
- `render/render.mjs` starts a static server and headless Chrome (`--use-angle=d3d11`, which picks the discrete GPU on Windows), and waits for `window.READY`.
- Frames are rendered in batches of 12 inside the page, read back with `gl.readPixels`, base64'd, and piped raw RGBA to ffmpeg.
- ffmpeg: `vflip` (GL is bottom-up) → nearest ×6 upscale → `hevc_nvenc p7 hq, cq14, 80-140 Mbps`, `hvc1` tag.
- `--preview` uses ×2 and `h264_nvenc cq23`.
- The QA gate runs before final renders (F-027).
- A final video = `out/<slug>/<slug>.mp4`, plus make share copies (`_1080p`, `_phone` < 30 MB).

## Audio (VO-only by default; music/SFX tools are optional)
- `tools/ingest-vo.mjs <slug> latest` - takes the newest `tts-*.wav|mp3` from ~/Downloads (override with TTS_DOWNLOADS): trim, −16 LUFS, 0.35 s lead-in, whisper large-v3-turbo with `-dtw large.v3.turbo -nfa` → `words.json` (onsets within ~20-30 ms, verified against a 10 ms energy envelope).
- `tools/synth.mjs` - deterministic PS1-SPU-style music beds (`dusk|lab|drive|glitch|wonder`) and SFX (`whoosh blip thump static click riser boot key hum`).
- `tools/mix.mjs <slug>` - VO + sidechain-ducked music + SFX cues → two-pass loudnorm −14 LUFS, −1 dBTP.
