#!/usr/bin/env python3
"""Sound cues for a miniature video: a soft pop on every shot cut + any extra hits you name.
  cues.py PROJECT_DIR OUT.json [--cut pop-medium-in] [--gain 0.3] [--extra "boom-hit-soft@31.2,riser-1s-soft@29.0"]
IDs come from sfxkit/sounds.json (CC0). t = where the sound's sync point lands.
"""
import argparse, json
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("proj"); ap.add_argument("out"); ap.add_argument("--cut", default="pop-medium-in")
ap.add_argument("--gain", type=float, default=0.3); ap.add_argument("--extra", default="")
a = ap.parse_args(); L = json.load(open(Path(a.proj) / "audio" / "lines.json"))["lines"]
cues = [{"id": a.cut, "t": round(max(0.0, l["start"] - 0.08), 3), "gain": a.gain} for l in L[1:]]
for e in filter(None, a.extra.split(",")):
    i, t = e.split("@"); cues.append({"id": i.strip(), "t": float(t), "gain": a.gain})
json.dump(cues, open(a.out, "w"), indent=1); print(f"{len(cues)} cues -> {a.out}")
