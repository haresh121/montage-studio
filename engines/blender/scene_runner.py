"""Headless Blender scene runner (always a separate process, never the user's open file).
  blender -b --factory-startup -P scene_runner.py -- SCENE.py OUT_DIR W H FPS DUR T0 [SAMPLES] [EVERY]
SCENE.py defines build(ctx) and returns update(t) (t = seconds inside the clip). ctx has W, H, fps, dur, t0 and the kits:
  ctx.K = minikit (toy materials, wood, stage, aim, orbit, primitives), ctx.F = figkit (stick/chibi figures, poses).
  ctx.cues = {name: project seconds, compare with ctx.t0 + t} from the scene's "cues" (word refs); ctx.anchors = {} - put objects or (t)->(x,y,z) in it and
  their screen positions go to OUT_DIR/anchors.json for HTML overlays (labels, force arrows, gauges) that follow the model.
Frames -> OUT_DIR/f00000.jpg ... (EVERY>1 renders every Nth frame and copies: stop-motion look).
"""
import sys, os, importlib.util, shutil, math, json
argv = sys.argv[sys.argv.index("--") + 1:]
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
import minikit as K
scene_py, out = os.path.abspath(argv[0]), argv[1]
W, H, fps, dur, t0 = int(argv[2]), int(argv[3]), int(argv[4]), float(argv[5]), float(argv[6])
samples = int(argv[7]) if len(argv) > 7 else 32
every = int(argv[8]) if len(argv) > 8 else 1
try:
    import figkit as F
except Exception:
    F = None
class Ctx: pass
ctx = Ctx(); ctx.W, ctx.H, ctx.fps, ctx.dur, ctx.t0, ctx.K, ctx.F, ctx.bpy, ctx.math = W, H, fps, dur, t0, K, F, bpy, math
ctx.cues = json.loads(os.environ.get("STUDIO_CUES") or "{}"); ctx.anchors = {}
K.reset()
spec = importlib.util.spec_from_file_location("scene", scene_py); mod = importlib.util.module_from_spec(spec)
sys.path.insert(0, os.path.dirname(scene_py)); spec.loader.exec_module(mod)
update = mod.build(ctx)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.fps = W, H, fps
eng = os.environ.get("SHORTS_ENGINE", "auto")
if eng in ("auto", ""):  # EEVEE where a GPU exists (fast), Cycles on headless servers
    eng = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items} else "BLENDER_EEVEE"
sc.render.engine = eng
if eng == "CYCLES":
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
elif hasattr(sc.eevee, "taa_render_samples"):
    sc.eevee.taa_render_samples = samples
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
n = int(round(dur * fps)); last = None; tracks = {}
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


def _anchor_pts():
    for k, o in ctx.anchors.items():
        p = Vector(o(f / fps)) if callable(o) else (o.matrix_world.translation if hasattr(o, "matrix_world") else Vector(o))
        c = world_to_camera_view(sc, sc.camera, p)
        tracks.setdefault(k, []).append([round(c.x * W, 1), round((1 - c.y) * H, 1)])


for f in range(n):
    p = os.path.join(out, f"f{f:05d}.jpg")
    if every > 1 and f % every and last:
        shutil.copyfile(last, p)
        for k in tracks:
            tracks[k].append(tracks[k][-1])
        continue
    update(f / fps)
    bpy.context.view_layer.update()
    _anchor_pts()
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    last = p
    if f % 30 == 0:
        print(f"frame {f}/{n}", flush=True)
if tracks:
    json.dump({"fps": fps, "t0": t0, "names": tracks}, open(os.path.join(out, "anchors.json"), "w"))
