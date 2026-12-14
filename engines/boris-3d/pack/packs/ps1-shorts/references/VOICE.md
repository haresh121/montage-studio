# Voice: TTS, densify, word timing

Audio is **VO only** by default (no music, no SFX). The narrator carries the pace, and the edit is cut to the words.

## 1. Generate
- Default voice: any clear, energetic TTS voice at its highest quality setting, exported as WAV. Any TTS works (cloud or local, e.g. Piper/Kokoro); the pipeline only needs a WAV/MP3.
- Speed: **1.2×** for normal scripts, or **1.1× followed by densify** (below) for the dense, breathless reference delivery.
- Paste the exact `vo.txt`. Write commas only where a breath is natural: TTS turns every comma and full stop into dead air.
- Target: **3.2-3.6 words/s** delivered (reference median 3.44), first word < 0.1 s.

## 2. Densify (optional, recommended at 1.1×)
```bash
python tools/densify.py videos/<slug>/vo_raw.mp3 videos/<slug>/vo_dense.wav
```
- Silence = 10 ms windows with RMS < −55 dBFS AND peak < −43 dBFS. Voice regions are padded (50 ms after the offset, 35 ms before the onset) and never touched.
- Gaps under 160 ms (stop closures inside words) are left alone. Longer gaps shrink toward 100 ms (capped at 180 ms): `keep + 0.2·(G − keep)`, cut from the middle of the silence with a 10 ms equal-power crossfade.
- It self-checks (and fails loudly): every removed window was sub-threshold, and the voiced duration in = out (±1%). It writes `vo_dense.densify.json` with the cuts and a time map.
- Typical result: 38-40 s raw → 35-36 s.

## 3. Ingest (loudness + word timing)
```bash
node tools/ingest-vo.mjs <slug> videos/<slug>/vo_dense.wav --lead 0.03     # or: <slug> latest  (newest tts-* in ~/Downloads)
```
- Trims leading and trailing silence, normalises to −16 LUFS / −1.5 dBTP, adds the lead-in and a 0.6 s tail → `videos/<slug>/vo.wav`.
- whisper.cpp large-v3-turbo with DTW gives token offsets. Those are merged into words, snapped to the energy envelope and aligned to the script text, so captions show the exact script words → `words.json` (`[{w, t0, t1}]`) + `transcript.txt`.
- Measured accuracy: onsets within ~20-30 ms (< 1 frame at 30 fps).
- **Check:** every script word was recovered. Numbers are a known trap: "a hundred and twenty" may come back as "120", giving non-monotonic times (F-069 related). Fix those words' times by hand in `words.json`.
- Set `meta.audio: 'vo.wav'` in the scene. The renderer muxes it (or `mix.wav` if one exists).

### Installing whisper.cpp
```bash
git clone https://github.com/ggml-org/whisper.cpp && cd whisper.cpp
cmake -B build -DGGML_CUDA=1        # drop the CUDA flag without an NVIDIA GPU (use -DGGML_METAL=1 on a Mac)
cmake --build build --config Release -j
sh ./models/download-ggml-model.sh large-v3-turbo && mv models/ggml-large-v3-turbo.bin .
```
Then set `WHISPER_DIR` to that folder, or put `whisper.cpp/` next to the project folder.

## 4. No TTS yet? Block the edit first
`node tools/fake-words.mjs <slug> --wps 3.4` writes evenly paced placeholder timing from `vo.txt`. Phrase-anchored beats, captions and QA all work, and re-ingesting the real VO re-times the whole edit automatically, because beats are anchored to words, not seconds.

## 5. Music / SFX (opt-in only)
`tools/synth.mjs music|sfx` makes deterministic PS1-SPU-style beds (`dusk|lab|drive|glitch|wonder`) and SFX (`whoosh blip thump static click riser boot key hum`). `tools/mix.mjs <slug>` sidechain-ducks them under the VO and runs a two-pass loudnorm to −14 LUFS / −1 dBTP. A video opts in by returning `audio: { music: {...}, sfx: [{t, name, db}] }` from `build()`.
