"""Render the scenes that are not plain HTML into clips/<scene>.mp4 (silent, profile size, scene length + 1.2 s).

renderer: blender   {"script": "scenes/s3.py"}  scene script: build(ctx) -> update(t)   (Blender, headless; never the open file)
          threejs   {"script": "scenes/s3.js"}  module: export function init(THREE, ctx) -> update(t)
          manim     {"script": "scenes/s3.py", "class": "Scene3"}
          footage   {"src": "talk.mp4", "from": 12.0, "crop": "face|center|x,y,w,h", "speed": 1.0}
          screen    {"url": "https://...", "actions": [{"do": "click", "sel": "text=Pricing"}, {"do": "scroll", "y": 800}, ...]}
Each clip covers the scene plus 0.6 s on both sides so transitions have picture to move.
"""
import json, os, shutil, subprocess, sys
from pathlib import Path

from .. import hw
from ..project import Project

ROOT = Path(__file__).resolve().parents[2]
PAD = 0.6


def _span(s):
    a = max(0.0, s["_t0"] - PAD)
    return a, s["_t1"] + PAD - a


def encode(frames_glob_dir, out, fps):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", str(frames_glob_dir / "f%05d.jpg"),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", "-g", str(fps), str(out)], check=True)


def blender(P, s, out):
    exe = hw.get()["blender"]
    if not exe:
        if s.get("fallback"):
            print(f"  {s['id']}: no Blender, using three.js fallback {s['fallback']}")
            return threejs(P, dict(s, script=s["fallback"]), out)
        sys.exit("Blender not found and no three.js fallback given")
    a, d = _span(s)
    fr = P.p("clips", f"{s['id']}_frames"); shutil.rmtree(fr, ignore_errors=True); fr.mkdir(parents=True)
    env = dict(os.environ, SHORTS_ENGINE=os.environ.get("SHORTS_ENGINE", "auto"))
    subprocess.run([exe, "-b", "--factory-startup", "-P", str(ROOT / "engines" / "blender" / "scene_runner.py"), "--",
                    str(P.p(s["script"])), str(fr), str(P.w), str(P.h), str(P.fps), f"{d:.3f}", f"{a:.3f}",
                    str(s.get("samples", 32)), str(s.get("every", 1))], check=True, env=env)
    encode(fr, out, P.fps); shutil.rmtree(fr, ignore_errors=True)


def threejs(P, s, out):
    a, d = _span(s)
    fr = P.p("clips", f"{s['id']}_frames"); shutil.rmtree(fr, ignore_errors=True); fr.mkdir(parents=True)
    node = "node.exe" if os.name == "nt" else "node"
    subprocess.run([node, str(ROOT / "engines" / "threejs" / "render_scene.mjs"), str(P.p(s["script"])), str(fr), str(P.w), str(P.h),
                    str(P.fps), f"{d:.3f}", f"{a:.3f}"], check=True, cwd=str(ROOT))
    encode(fr, out, P.fps); shutil.rmtree(fr, ignore_errors=True)


def manim(P, s, out):
    a, d = _span(s)
    md = P.p("clips", f"{s['id']}_manim")
    subprocess.run([sys.executable, "-m", "manim", "render", "-q", "h", "--fps", str(P.fps), "-r", f"{P.w},{P.h}",
                    "--media_dir", str(md), "--format", "mp4", str(P.p(s["script"])), s["class"]], check=True)
    mp4 = max(md.rglob("*.mp4"), key=lambda f: f.stat().st_mtime)
    # hold the last frame so the clip covers the scene, trim if longer
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-vf", f"tpad=stop_mode=clone:stop_duration={d:.2f},fps={P.fps}",
                    "-t", f"{d:.3f}", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(out)], check=True)


def face_track(path, t0, dur, W, H):
    """x-centre of the main face over time (OpenCV Haar, smoothed) -> list of (t, cx_fraction)."""
    import cv2, numpy as np
    cap = cv2.VideoCapture(str(path)); fps = cap.get(cv2.CAP_PROP_FPS) or 30
    yunet = hw.HOME / "models" / "face_detection_yunet_2023mar.onnx"
    if not yunet.exists():  # tiny face detector (OpenCV Zoo); only used to steer the crop
        import urllib.request
        yunet.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve("https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx", yunet)
    det = cv2.FaceDetectorYN.create(str(yunet), "", (640, 360), 0.7)
    pts, t = [], t0
    while t < t0 + dur:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, im = cap.read()
        if not ok:
            break
        g = cv2.resize(im, (640, int(640 * im.shape[0] / im.shape[1])))
        det.setInputSize((g.shape[1], g.shape[0]))
        _, f = det.detect(g)
        if f is not None and len(f):
            x, y, w, h = max(f[:, :4], key=lambda r: r[2] * r[3]); pts.append((t - t0, (x + w / 2) / g.shape[1]))
        t += 0.5
    if not pts:
        return [(0, 0.5)]
    xs = np.array([p[1] for p in pts]); xs = np.convolve(np.pad(xs, 2, mode="edge"), np.ones(5) / 5, "valid")  # steady camera
    return [(p[0], float(x)) for p, x in zip(pts, xs)]


def footage(P, s, out):
    a, d = _span(s)
    src = P.p("assets", s["src"])
    t0 = (s["_t0"] if s.get("sync") else float(s.get("from", 0))) - (s["_t0"] - a)  # sync: footage time = project time
    sp = float(s.get("speed", 1.0))
    crop = s.get("crop", "center")
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                    "-of", "json", str(src)], capture_output=True, text=True).stdout)["streams"][0]
    iw, ih = pr["width"], pr["height"]
    tw = min(iw, int(ih * P.w / P.h)); th = min(ih, int(iw * P.h / P.w))
    z = float(s.get("zoom", 1.0)); tw, th = int(tw / z) // 2 * 2, int(th / z) // 2 * 2  # punch-in
    if crop == "face" and P.h > P.w:
        trk = face_track(src, max(0, t0), d * sp, iw, ih)
        # piecewise x expression: hold each tracked centre for its 0.5 s window
        expr = "+".join(f"between(t,{tt:.2f},{tt + 0.5:.2f})*{max(0, min(iw - tw, cx * iw - tw / 2)):.0f}" for tt, cx in trk)
        vf = f"crop={tw}:{th}:'{expr}':{max(0, int((ih - th) * 0.35))}"  # keep the face in the upper part on punch-ins
    elif "," in str(crop):
        x, y, w, h = [float(v) for v in crop.split(",")]
        vf = f"crop={int(w * iw)}:{int(h * ih)}:{int(x * iw)}:{int(y * ih)}"
    else:
        vf = f"crop={tw}:{th}:(iw-{tw})/2:(ih-{th})/2"
    vf += f",scale={P.w}:{P.h}:flags=lanczos,setpts=PTS/{sp},fps={P.fps}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, t0):.3f}", "-i", str(src), "-t", f"{d * sp:.3f}", "-vf", vf, "-an",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", str(out)], check=True)


def screen(P, s, out):
    """Record a website with Playwright (Chromium), following the scene's actions, then fit to the frame."""
    from playwright.sync_api import sync_playwright
    a, d = _span(s)
    vw, vh = (1280, 720) if P.w >= P.h else (430, 932)  # desktop for landscape, phone viewport for Shorts
    tmp = P.p("clips", f"{s['id']}_rec"); shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
    with sync_playwright() as p:
        px = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
        b = p.chromium.launch(proxy={"server": px} if px else None)
        ctx = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2, record_video_dir=str(tmp),
                            record_video_size={"width": vw * 2, "height": vh * 2}, is_mobile=P.h > P.w)
        pg = ctx.new_page(); pg.goto(s["url"], wait_until="networkidle")
        for act in s.get("actions", []):
            k = act["do"]
            if k == "click": pg.click(act["sel"])
            elif k == "type": pg.fill(act["sel"], act["text"])
            elif k == "scroll": pg.mouse.wheel(0, act.get("y", 600))
            elif k == "hover": pg.hover(act["sel"])
            elif k == "goto": pg.goto(act["url"], wait_until="networkidle")
            pg.wait_for_timeout(int(act.get("wait", 0.8) * 1000))
        pg.wait_for_timeout(int(max(0, d - 1) * 1000) if not s.get("actions") else 600)
        ctx.close(); b.close()
    rec = next(tmp.glob("*.webm"))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(rec), "-vf", f"scale={P.w}:{P.h}:force_original_aspect_ratio=increase,crop={P.w}:{P.h},fps={P.fps}",
                    "-t", f"{d:.3f}", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", str(out)], check=True)
    shutil.rmtree(tmp, ignore_errors=True)


RUN = dict(blender=blender, threejs=threejs, manim=manim, footage=footage, screen=screen)


def run(proj, only=None):
    P = Project(proj)
    P.p("clips").mkdir(exist_ok=True)
    for s in P.d["scenes"]:
        r = s.get("renderer", "html")
        if r == "html" or (only and s["id"] not in only.split(",")):
            continue
        out = P.p(s.get("clip") or f"clips/{s['id']}.mp4")
        print(f"[{s['id']}] {r} -> {out.name} ({s['_dur']:.1f}s)")
        RUN[r](P, s, out)
