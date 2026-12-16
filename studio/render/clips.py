"""Render the scenes that are not plain HTML into clips/<scene>.mp4 (silent, profile size, scene length + 1.2 s).

renderer: threejs   {"script": "scenes/s3.js"}  module: export function init(THREE, ctx) -> update(t)
                    takes "cues": {"prop": "propeller"} (word -> ctx.cues.prop, project seconds) and exports
                    ctx.anchors screen tracks to clips/<id>.anchors.json for label / force / gauge / mark overlays.
                    3D objects with real shapes are Sculta models: models/<name>.sculta -> assets/models/<name>.glb
                    (built here automatically when the .sculta is newer; or `studio models PROJ`), loaded with
                    await K.glb(THREE, "assets/models/<name>.glb") from /kit3d.js.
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


def models(P, force=False, only=None):
    """Build PROJ/models/*.sculta -> PROJ/assets/models/*.glb (Sculta, strict watertight) when missing or older."""
    srcs = sorted(P.p("models").glob("*.sculta")) if P.p("models").exists() else []
    stale = [m.stem for m in srcs if force or not P.p("assets", "models", f"{m.stem}.glb").exists()
             or P.p("assets", "models", f"{m.stem}.glb").stat().st_mtime < m.stat().st_mtime]
    if only:
        stale = [n for n in stale if n in only]
    if not stale:
        return 0
    r = subprocess.run([sys.executable, str(ROOT / "engines" / "sculta" / "build.py"), str(P.dir), "--only", ",".join(stale)])
    if r.returncode:
        sys.exit("Sculta model build failed (see above): fix the .sculta script")
    return len(stale)


def blender(P, s, out):
    """Blender was removed (3D = Sculta models + three.js). Old projects: use the scene's three.js 'fallback'."""
    if s.get("fallback"):
        print(f"  {s['id']}: renderer 'blender' is gone, rendering its three.js fallback {s['fallback']}")
        return threejs(P, dict(s, script=s["fallback"]), out)
    sys.exit(f"{s['id']}: renderer 'blender' was removed. Rewrite the scene as renderer 'threejs' "
             "(model objects with Sculta: models/*.sculta, see docs/PROJECT.md)")


def cues(P, s, a):
    """Cues {name: word ref ('propeller', 'spin#2') | seconds} -> PROJECT seconds, from the project-level "cues" plus the scene's.
    Word refs are searched over the whole voiceover, so one 3D script can be shared by every scene and keep its state
    (scene scripts use T = ctx.t0 + t, the project clock)."""
    allc = dict(P.d.get("cues") or {}, **(s.get("cues") or {}))
    return {k: round(float(v) if isinstance(v, (int, float)) else P.when(v, 0.0, 1e9, f"cues.{k}"), 3) for k, v in allc.items()}


def _keep_anchors(fr, out):
    f = fr / "anchors.json"
    if f.exists():
        shutil.copy2(f, out.with_suffix(".anchors.json"))


def threejs(P, s, out):
    a, d = _span(s)
    fr = P.p("clips", f"{s['id']}_frames"); shutil.rmtree(fr, ignore_errors=True); fr.mkdir(parents=True)
    node = "node.exe" if os.name == "nt" else "node"
    subprocess.run([node, str(ROOT / "engines" / "threejs" / "render_scene.mjs"), str(P.p(s["script"])), str(fr), str(P.w), str(P.h),
                    str(P.fps), f"{d:.3f}", f"{a:.3f}", json.dumps(cues(P, s, a))], check=True, cwd=str(ROOT))
    encode(fr, out, P.fps); _keep_anchors(fr, out); shutil.rmtree(fr, ignore_errors=True)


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
    """Record a website with Playwright by stepping it frame by frame (smooth scrolls, typed text), then fit to the frame.
    Frame stepping needs no screen-recorder build and gives the same result on every machine."""
    from playwright.sync_api import sync_playwright
    a, d = _span(s)
    vw, vh = (1280, 720) if P.w >= P.h else (430, 932)  # desktop for landscape, phone viewport for Shorts
    fr = P.p("clips", f"{s['id']}_frames"); shutil.rmtree(fr, ignore_errors=True); fr.mkdir(parents=True)
    n = [0]
    total = int(round(d * P.fps))

    def snap(pg, k=1):
        if n[0] >= total:
            return
        f = fr / f"f{n[0]:05d}.jpg"; pg.screenshot(path=str(f), type="jpeg", quality=90); n[0] += 1
        for _ in range(k - 1):
            if n[0] < total:
                shutil.copyfile(f, fr / f"f{n[0]:05d}.jpg"); n[0] += 1

    with sync_playwright() as p:
        px = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
        kw = dict(proxy={"server": px} if px else None)
        try:
            b = p.chromium.launch(**kw)
        except Exception:  # Playwright's own browser not installed: use the system Chrome
            exe = next((c for c in (os.environ.get("CHROME_PATH"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                                    "C:/Program Files/Google/Chrome/Application/chrome.exe", "/usr/bin/google-chrome", "/usr/bin/chromium")
                        if c and os.path.exists(c)), None)
            if not exe:
                raise
            b = p.chromium.launch(executable_path=exe, **kw)
        mob = P.h > P.w
        ua = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Mobile Safari/537.36" if mob else None)
        ctx = b.new_context(viewport={"width": vw, "height": vh}, device_scale_factor=2, is_mobile=mob, has_touch=mob, user_agent=ua)
        pg = ctx.new_page(); pg.goto(s["url"], wait_until="networkidle"); pg.wait_for_timeout(400)
        snap(pg, int(P.fps * 0.6))
        for act in s.get("actions", []):
            k = act["do"]
            if k == "scroll":
                y = act.get("y", 600); step = 22 if y > 0 else -22
                for _ in range(max(1, abs(y) // 22)):
                    pg.mouse.wheel(0, step); pg.wait_for_timeout(16); snap(pg)
            elif k == "type":
                pg.click(act["sel"])
                for ch in act["text"]:
                    pg.keyboard.type(ch); snap(pg)
            elif k in ("click", "hover"):
                el = pg.locator(act["sel"]).first; el.scroll_into_view_if_needed(); el.hover(); snap(pg, 4)
                if k == "click":
                    el.click(); pg.wait_for_load_state("networkidle")
            elif k == "goto":
                pg.goto(act["url"], wait_until="networkidle")
            snap(pg, int(P.fps * act.get("wait", 0.8)))
        while n[0] < total:  # hold the last view to the end of the scene
            snap(pg, total - n[0])
        ctx.close(); b.close()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(P.fps), "-i", str(fr / "f%05d.jpg"),
                    "-vf", f"scale={P.w}:{P.h}:force_original_aspect_ratio=increase,crop={P.w}:{P.h}",
                    "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", str(out)], check=True)
    shutil.rmtree(fr, ignore_errors=True)


RUN = dict(blender=blender, threejs=threejs, manim=manim, footage=footage, screen=screen)


def run(proj, only=None):
    P = Project(proj)
    P.p("clips").mkdir(exist_ok=True)
    models(P)
    for s in P.d["scenes"]:
        r = s.get("renderer", "html")
        if r == "html" or (only and s["id"] not in only.split(",")):
            continue
        out = P.p(s.get("clip") or f"clips/{s['id']}.mp4")
        print(f"[{s['id']}] {r} -> {out.name} ({s['_dur']:.1f}s)")
        RUN[r](P, s, out)
