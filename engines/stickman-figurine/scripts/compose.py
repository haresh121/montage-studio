#!/usr/bin/env python3
"""Final step for both routes (Blender default, three.js fallback): captions on top of the rendered frames + audio.

  compose.py PROJECT_DIR OUT.mp4 [--style sticker] [--accent 255,92,56] [--frames frames | --clean clean.mp4] [--fps 30]
  compose.py PROJECT_DIR sheet.jpg --sheet 12 [...]      contact sheet with captions, from whatever frames exist

PROJECT_DIR needs audio/words.json and frames/subjects.json (+ audio/mix.wav to get sound).
Narration captions avoid every subject box; character lines become speech bubbles pointing at the speaker's head.
"""
import argparse, json, math, subprocess, sys
from pathlib import Path
import numpy as np, cv2
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE / "captions"))
from captions import Captioner
W, H = 1080, 1920

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("proj"); ap.add_argument("out")
    ap.add_argument("--style", default="punch"); ap.add_argument("--accent", default="255,92,56")
    ap.add_argument("--frames", default="frames"); ap.add_argument("--clean"); ap.add_argument("--fps", type=int, default=30); ap.add_argument("--sheet", type=int)
    a = ap.parse_args(); P = Path(a.proj); fd = P / a.frames
    sj = json.load(open(fd / "subjects.json")); sj.pop("fps", None); keys = sorted(int(k) for k in sj)
    meta = json.load(open(P / "audio" / "lines.json")); T = meta["duration"]; n = int(round(T * a.fps))
    near = lambda f: min(keys, key=lambda k: abs(k - f))
    def boxes(t):
        e = sj[str(near(int(round(t * a.fps))))]; b = list(e["subjects"]); y0, y1 = e["band"]
        return b
    reader = None
    if a.clean:
        reader = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(P / a.clean), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    def frame(f):
        if reader is not None: return np.frombuffer(reader.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3).copy()
        p = fd / f"f{near(f):05d}.jpg"; return cv2.cvtColor(cv2.imread(str(p)), cv2.COLOR_BGR2RGB)
    def proxy(t):
        p = fd / f"f{near(int(round(t * a.fps))):05d}.jpg"
        im = cv2.imread(str(p)) if p.exists() else None
        if im is None and a.clean:  # no frame files here: grab a small frame from the clean video
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(P / a.clean), "-frames:v", "1", "-vf", f"scale={W // 8}:{H // 8}",
                                  "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
            if len(raw) == (W // 8) * (H // 8) * 3: im = cv2.resize(np.frombuffer(raw, np.uint8).reshape(H // 8, W // 8, 3), (W, H))
        return None if im is None else cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2RGB), (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    cap = Captioner(P / "audio" / "words.json", style=a.style, accent=tuple(int(x) for x in a.accent.split(",")), lines=P / "audio" / "lines.json")
    def anchors(f): return sj[str(near(f))].get("anchors")
    cap.plan(boxes, proxy); cap.save(P / "audio" / f"captions_{a.style}.json")
    if a.sheet:
        ts = np.linspace(0.4, T - 0.3, a.sheet); cols = 6; rows = math.ceil(len(ts) / cols); tw, th = 270, 480
        sheet = np.full((rows * (th + 30), cols * tw, 3), 20, np.uint8)
        for i, t in enumerate(ts):
            f = near(int(round(t * a.fps))); im = cap.draw(frame(f), f / a.fps, anchors=anchors(f)); r, c = divmod(i, cols)
            sheet[r * (th + 30):r * (th + 30) + th, c * tw:(c + 1) * tw] = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
            cv2.putText(sheet, f"{f / a.fps:.1f}s", (c * tw + 8, r * (th + 30) + th + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (230, 230, 230), 1)
        cv2.imwrite(a.out, cv2.cvtColor(sheet, cv2.COLOR_RGB2BGR)); print("wrote", a.out); return
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-"]
    mix = P / "audio" / "mix.wav"
    if mix.exists(): cmd += ["-i", str(mix), "-c:a", "aac", "-b:a", "192k", "-shortest"]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen(cmd + ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    for f in range(n): ff.stdin.write(cap.draw(frame(f), f / a.fps, anchors=anchors(f)).tobytes())
    ff.stdin.close(); ff.wait(); print(f"wrote {a.out}: {n} frames, {T:.1f} s, style {a.style}")

if __name__ == "__main__": main()
