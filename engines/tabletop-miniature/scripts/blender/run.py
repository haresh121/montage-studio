"""Blender runner (default route). Run headless, never inside the user's open Blender session:
  blender -b --factory-startup -P run.py -- STORY.py PROJECT_DIR [--every N] [--times 1,5.2] [--from s --to s] [--fps 30] [--samples 24]
PROJECT_DIR/audio/lines.json gives the timing. Writes PROJECT_DIR/frames/fNNNNN.jpg + frames/subjects.json
(same format as the three.js route, so compose.py is shared) and frames/progress.txt while it runs.
"""
import sys, os, json, math, time, importlib.util
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
import minikit as K

def opt(k, d=None):
    return argv[argv.index("--" + k) + 1] if "--" + k in argv else d

story_path, proj = os.path.abspath(argv[0]), os.path.abspath(argv[1])
fps = int(opt("fps", 30)); meta = json.load(open(os.path.join(proj, "audio", "lines.json"))); lines, T = meta["lines"], meta["duration"]
out = os.path.join(proj, opt("out", "frames")); os.makedirs(out, exist_ok=True)
if opt("times"): frames = [round(float(s) * fps) for s in opt("times").split(",")]
else: frames = list(range(round(float(opt("from", 0)) * fps), round(float(opt("to", T)) * fps), int(opt("every", 1))))

K.reset()
spec = importlib.util.spec_from_file_location("story", story_path); story = importlib.util.module_from_spec(spec); sys.path.insert(0, os.path.dirname(story_path)); spec.loader.exec_module(story)
co, tgt = K.stage(**getattr(story, "STAGE", {}))
sc = bpy.context.scene
if hasattr(sc.eevee, "taa_render_samples"): sc.eevee.taa_render_samples = int(opt("samples", 24))
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
update, shots = story.build(lines, T)
starts = [0.0 if i == 0 else max(0.0, lines[s["line"]]["start"] - 0.08) for i, s in enumerate(shots)]
sun = bpy.data.objects["sun"]
sf = os.path.join(out, "subjects.json"); subj = json.load(open(sf)) if os.path.exists(sf) else {}
t0 = time.time()
for n, f in enumerate(frames):
    t = f / fps; i = 0
    while i + 1 < len(starts) and t >= starts[i + 1]: i += 1
    s = shots[i]; t1 = starts[i + 1] if i + 1 < len(starts) else T; u = (t - starts[i]) / max(t1 - starts[i], 0.01)
    update(t)
    for j, sj in enumerate(shots):  # every shot sets its own state (past shots finished, future shots at start)
        if sj.get("update"):
            tj1 = starts[j + 1] if j + 1 < len(starts) else T
            sj["update"](t, min(1.0, max(0.0, (t - starts[j]) / max(tj1 - starts[j], 0.01))))
    c = s["camera"](t, u); K.aim(co, tgt, c["pos"], c["look"], c.get("focus"), c.get("fov", 38), c.get("fstop", 2.0))
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(out, f"f{f:05d}.jpg"); bpy.ops.render.render(write_still=True)
    boxes = [b for b in (K.screen_box([o], co) for o in s["subjects"](t, u)) if b]
    from bpy_extras.object_utils import world_to_camera_view
    fy = world_to_camera_view(sc, co, c.get("focus") or c["look"]).y
    subj[str(f)] = {"subjects": boxes, "band": [(1 - fy - 0.1) * K.H, (1 - fy + 0.1) * K.H], "shot": i}
    if n % 10 == 0 or n == len(frames) - 1:
        json.dump({**subj, "fps": fps}, open(sf, "w"))
        open(os.path.join(out, "progress.txt"), "w").write(f"{n + 1}/{len(frames)} {(time.time() - t0) / (n + 1):.2f}s/frame")
print("DONE", len(frames), "frames", round(time.time() - t0, 1), "s")
