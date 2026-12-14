"""Figure-story runner for Blender (default route). Run headless, never in the user's open session:
  blender -b --factory-startup -P run.py -- STORY.py PROJECT_DIR [--times 1,5.2] [--every N] [--from s --to s] [--fps 30] [--samples 24] [--out frames]
Needs PROJECT_DIR/audio/lines.json (+ audio/talk.json for mouths). Writes frames/fNNNNN.jpg + frames/subjects.json with, per frame,
subject boxes, the sharp band and 'anchors' (screen point above each speaking character's head, for speech bubbles).
Stop-motion looks (STEP = 12 in the story) render 12 unique poses per second with a tiny per-step jitter, and repeat each pose.
"""
import sys, os, json, math, time, shutil, random, importlib.util
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
from bpy_extras.object_utils import world_to_camera_view
import minikit as K, figkit as F

def opt(k, d=None): return argv[argv.index("--" + k) + 1] if "--" + k in argv else d
story_path, proj = os.path.abspath(argv[0]), os.path.abspath(argv[1])
fps = int(opt("fps", 30)); meta = json.load(open(os.path.join(proj, "audio", "lines.json"))); lines, T = meta["lines"], meta["duration"]
tj = os.path.join(proj, "audio", "talk.json"); TALK = json.load(open(tj)) if os.path.exists(tj) else {"fps": fps, "speakers": {}}
def talk(name, t):
    a = TALK["speakers"].get(name); 
    if not a: return 0.0
    i = int(t * TALK["fps"]); return a[i] if 0 <= i < len(a) else 0.0
out = os.path.join(proj, opt("out", "frames")); os.makedirs(out, exist_ok=True)
if opt("times"): frames = [round(float(s) * fps) for s in opt("times").split(",")]
else: frames = list(range(round(float(opt("from", 0)) * fps), round(float(opt("to", T)) * fps), int(opt("every", 1))))

K.reset()
spec = importlib.util.spec_from_file_location("story", story_path); story = importlib.util.module_from_spec(spec); sys.path.insert(0, os.path.dirname(story_path)); spec.loader.exec_module(story)
co, tgt = K.stage(**getattr(story, "STAGE", {}))
sc = bpy.context.scene
if hasattr(sc.eevee, "taa_render_samples"): sc.eevee.taa_render_samples = int(opt("samples", 24))
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
update, shots, cast = story.build(lines, T, talk)
STEP = getattr(story, "STEP", 0)  # 12 = stop-motion on twos (at 24-ish feel), 0 = smooth
starts = [0.0 if i == 0 else max(0.0, lines[s["line"]]["start"] - 0.08) for i, s in enumerate(shots)]
sf = os.path.join(out, "subjects.json"); subj = json.load(open(sf)) if os.path.exists(sf) else {}
base = {n: (tuple(r.location), tuple(r.rotation_euler)) for n, r in cast.items()}
t0 = time.time(); last_step, last_file = None, None
for n, f in enumerate(frames):
    t = f / fps; ta = math.floor(t * STEP) / STEP if STEP else t; step = math.floor(t * STEP) if STEP else None
    fn = os.path.join(out, f"f{f:05d}.jpg")
    if STEP and step == last_step and last_file and not opt("times"):
        shutil.copyfile(last_file, fn); subj[str(f)] = subj[str(frames[n - 1])]; continue
    i = 0
    while i + 1 < len(starts) and ta >= starts[i + 1]: i += 1
    s = shots[i]; t1 = starts[i + 1] if i + 1 < len(starts) else T; u = (ta - starts[i]) / max(t1 - starts[i], 0.01)
    update(ta)
    for j, sj in enumerate(shots):
        if sj.get("update"):
            tj1 = starts[j + 1] if j + 1 < len(starts) else T
            sj["update"](ta, min(1.0, max(0.0, (ta - starts[j]) / max(tj1 - starts[j], 0.01))))
    if STEP:  # hand-animated wobble: each figure shifts a hair between steps
        rj = random.Random(step)
        for r in cast.values(): r.location.x += rj.uniform(-0.03, 0.03); r.location.y += rj.uniform(-0.03, 0.03); r.rotation_euler.z += math.radians(rj.uniform(-0.4, 0.4))
    c = s["camera"](ta, u); K.aim(co, tgt, c["pos"], c["look"], c.get("focus"), c.get("fov", 38), c.get("fstop", 4.0))
    bpy.context.view_layer.update()
    for r in cast.values(): F.billboard(r, co)
    bpy.context.view_layer.update()
    sc.render.filepath = fn; bpy.ops.render.render(write_still=True); last_step, last_file = step, fn
    subs = s["subjects"](ta, u) if s.get("subjects") else list(cast.values())
    boxes = [b for b in (K.screen_box([o], co) for o in subs) if b]
    anchors = {}
    for name, r in cast.items():
        p = world_to_camera_view(sc, co, F.head_point(r))
        anchors[name] = [p.x * K.W, (1 - p.y) * K.H] if p.z > 0 else None
    fy = world_to_camera_view(sc, co, c.get("focus") or c["look"]).y
    subj[str(f)] = {"subjects": boxes, "band": [(1 - fy - 0.12) * K.H, (1 - fy + 0.12) * K.H], "anchors": anchors, "shot": i}
    if n % 10 == 0 or n == len(frames) - 1:
        json.dump({**subj, "fps": fps}, open(sf, "w"))
        open(os.path.join(out, "progress.txt"), "w").write(f"{n + 1}/{len(frames)} {(time.time() - t0) / (n + 1):.2f}s/frame")
json.dump({**subj, "fps": fps}, open(sf, "w"))
print("DONE", len(frames), "frames", round(time.time() - t0, 1), "s")
