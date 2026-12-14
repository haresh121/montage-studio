#!/usr/bin/env python3
"""Mouth-flap data: AUDIO_DIR/voice.wav + lines.json -> AUDIO_DIR/talk.json
{"fps": 30, "speakers": {"MIA": [0..1 per frame], "NARRATOR": [...]}} - how open each speaker's mouth is on each frame.
  talk.py AUDIO_DIR [--fps 30]
"""
import json, sys, argparse
from pathlib import Path
import numpy as np, soundfile as sf
ap = argparse.ArgumentParser(); ap.add_argument("dir"); ap.add_argument("--fps", type=int, default=30); a = ap.parse_args()
d = Path(a.dir); meta = json.load(open(d / "lines.json")); x, sr = sf.read(d / "voice.wav"); x = x if x.ndim == 1 else x.mean(1)
n = int(round(meta["duration"] * a.fps)); hop = sr / a.fps; out = {}
for ln in meta["lines"]:
    who = ln.get("speaker") or "NARRATOR"; arr = out.setdefault(who, np.zeros(n))
    f0, f1 = int(ln["start"] * a.fps), min(n, int(np.ceil(ln["end"] * a.fps)))
    rms = np.array([np.sqrt(np.mean(x[int(f * hop):int((f + 1) * hop)] ** 2) + 1e-12) for f in range(f0, f1)])
    if len(rms) == 0: continue
    v = np.clip(rms / (np.percentile(rms, 90) + 1e-9), 0, 1) ** 0.8
    v = np.convolve(v, [0.25, 0.5, 0.25], "same"); arr[f0:f1] = np.maximum(arr[f0:f1], v)
json.dump({"fps": a.fps, "speakers": {k: [round(float(v), 3) for v in arr] for k, v in out.items()}}, open(d / "talk.json", "w"))
print("talk.json:", {k: round(float(np.mean(v > 0.2)), 2) for k, v in out.items()})
