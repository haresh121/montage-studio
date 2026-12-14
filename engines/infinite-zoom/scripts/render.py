#!/usr/bin/env python3
"""Render an Infinite Zoom Story to a 1080x1920 MP4.

  render.py STORY.py AUDIO_DIR OUT.mp4 [--style ring] [--fps 30] [--workers 2]
  render.py STORY.py AUDIO_DIR sheet.jpg --sheet 12      contact sheet of 12 frames (with captions)
  render.py STORY.py AUDIO_DIR stills/ --times 1.0,4.2   full-size stills
  render.py STORY.py AUDIO_DIR - --check                 window rules + seam pop test (no files)

AUDIO_DIR needs lines.json + words.json (from audio/voice.py + audio/words.py); mix.wav is muxed when present.
The story module defines build(lines, T) -> Story, plus LOOK, CAPTION_STYLE, ACCENT, MUSIC.
"""
import argparse, importlib.util, json, math, os, subprocess, sys, time
from pathlib import Path
import numpy as np, cv2
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "zoom"), str(HERE / "captions")]
from engine import check_story, W, H
from captions import Captioner
import post

def load_story(path, audio):
    spec = importlib.util.spec_from_file_location("story", path); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    meta = json.load(open(Path(audio) / "lines.json")); lines = meta["lines"]; T = meta["duration"]
    return mod, mod.build(lines, T), lines, T

def frame_at(st, cap, lines, T, t, fps, scale=1.0, captions=True):
    p = st.p_at(t, lines, T); img = st.render(p, t, scale)
    k, M = st.base_matrix(p); L = st.layer(k)
    center, rate = None, 1.0
    if L is not None and L.window is not None:
        fx, fy = L.window.fixed_point(); center = (fx * scale, fy * scale)
        dp = abs(st.p_at(t + 1 / fps, lines, T) - p); rate = L.window.s ** (-dp)
    img = post.finish(img, st.look, center, rate)
    if captions and cap is not None and scale == 1.0:
        subs, ring = st.subjects(p); img = cap.draw(img, t, ring=ring)
    return img

def plan_captions(st, lines, T, words, style, out_plan):
    cap = Captioner(words, style=style, accent=st.accent)
    cap.plan(lambda t: st.subjects(st.p_at(t, lines, T))[0],
             lambda t: st.render(st.p_at(t, lines, T), t, 0.125))
    cap.save(out_plan); return cap

def worker(args):
    story, audio, plan, f0, f1, fps, seg = args
    mod, st, lines, T = load_story(story, audio); cap = Captioner.load(plan)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", seg], stdin=subprocess.PIPE)
    for f in range(f0, f1): ff.stdin.write(frame_at(st, cap, lines, T, f / fps, fps).tobytes())
    ff.stdin.close(); ff.wait(); return seg

def pop_test(st, lines, T):
    """Compare the frame just before and at each layer switch; a big difference means the window shape or 'over'
    art is visible inside the next layer's frame (it will 'pop')."""
    out = []
    ks = st.keys(lines, T)
    for (t0, p0), (t1, p1) in zip(ks, ks[1:]):
        lo, hi = sorted((p0, p1))
        for k in range(math.floor(lo) + 1, math.floor(hi) + 1):
            # time the camera actually crosses layer k (bisection on p_at), so moving things are where they will be
            lo_t, hi_t = t0, t1; inc = p1 > p0
            for _ in range(30):
                mid = (lo_t + hi_t) / 2; pm = st.p_at(mid, lines, T)
                if (pm < k) == inc: lo_t = mid
                else: hi_t = mid
            tm = hi_t; a = st.render(k - 1e-4, tm, 0.25).astype(np.float32); b = st.render(k, tm, 0.25).astype(np.float32)
            d = float(np.abs(a - b).mean()); out.append((k, round(d, 2)))
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("story"); ap.add_argument("audio"); ap.add_argument("out")
    ap.add_argument("--style"); ap.add_argument("--fps", type=int, default=30); ap.add_argument("--workers", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--sheet", type=int); ap.add_argument("--times"); ap.add_argument("--check", action="store_true"); ap.add_argument("--cues", action="store_true", help="write dive whoosh cues to OUT (json)")
    a = ap.parse_args(); t0 = time.time()
    mod, st, lines, T = load_story(a.story, a.audio); audio = Path(a.audio)
    if a.cues:  # one soft whoosh per dive (sync point at the middle of the dive) + a riser into a loop restart
        ks = st.keys(lines, T); cues = []
        for (t0, p0), (t1, p1) in zip(ks, ks[1:]):
            D = min(1.7, 0.5 * (t1 - t0)); cues.append({"id": "whoosh-slow-soft", "t": round(t1 - D / 2, 3), "gain": 0.3})
        json.dump(cues, open(a.out, "w"), indent=1); print(f"wrote {len(cues)} cues to {a.out}"); sys.exit(0)
    if a.check:
        probs = check_story(st); pops = pop_test(st, lines, T)
        print("window problems:", probs or "none"); print("seam test (mean abs diff, want < 4):", pops)
        sys.exit(1 if probs or any(d >= 4 for _, d in pops) else 0)
    style = a.style or getattr(mod, "CAPTION_STYLE", "punch")
    plan = audio / f"captions_{style}.json"; cap = plan_captions(st, lines, T, audio / "words.json", style, plan)
    if a.sheet or a.times:
        ts = [float(x) for x in a.times.split(",")] if a.times else list(np.linspace(0.3, T - 0.2, a.sheet))
        ims = [frame_at(st, cap, lines, T, t, a.fps) for t in ts]
        if a.times:
            Path(a.out).mkdir(parents=True, exist_ok=True)
            for t, im in zip(ts, ims): cv2.imwrite(str(Path(a.out) / f"t{t:06.2f}.png"), cv2.cvtColor(im, cv2.COLOR_RGB2BGR))
        else:
            cols = min(6, len(ims)); rows = math.ceil(len(ims) / cols); tw, th = 270, 480
            sheet = np.full((rows * (th + 30), cols * tw, 3), 20, np.uint8)
            for i, (t, im) in enumerate(zip(ts, ims)):
                r, cc = divmod(i, cols); sheet[r * (th + 30):r * (th + 30) + th, cc * tw:(cc + 1) * tw] = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
                cv2.putText(sheet, f"{t:.1f}s", (cc * tw + 8, r * (th + 30) + th + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (230, 230, 230), 1)
            cv2.imwrite(a.out, cv2.cvtColor(sheet, cv2.COLOR_RGB2BGR))
        print(f"wrote {a.out} in {time.time()-t0:.0f} s"); sys.exit(0)
    n = int(round(T * a.fps)); k = max(1, a.workers); bounds = [round(n * i / k) for i in range(k + 1)]
    tmp = Path(a.out).with_suffix(""); tmp.mkdir(parents=True, exist_ok=True)
    jobs = [(a.story, a.audio, str(plan), bounds[i], bounds[i + 1], a.fps, str(tmp / f"seg{i}.mp4")) for i in range(k)]
    from multiprocessing import Pool
    with Pool(k) as pool: segs = pool.map(worker, jobs)
    (tmp / "list.txt").write_text("".join(f"file '{Path(s).resolve()}'\n" for s in segs))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt")]
    mix = audio / "mix.wav"
    if mix.exists(): cmd += ["-i", str(mix), "-c:a", "aac", "-b:a", "192k", "-shortest"]
    subprocess.run(cmd + ["-c:v", "copy", "-movflags", "+faststart", a.out], check=True)
    import shutil; shutil.rmtree(tmp, ignore_errors=True)  # segment files are no longer needed
    print(f"wrote {a.out}: {n} frames, {T:.1f} s, style {style}, in {time.time()-t0:.0f} s")
