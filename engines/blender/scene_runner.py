"""Headless Blender scene runner (always a separate process, never the user's open file).
  blender -b --factory-startup -P scene_runner.py -- SCENE.py OUT_DIR W H FPS DUR T0 [SAMPLES] [EVERY]
SCENE.py defines build(ctx) and returns update(t) (t = seconds inside the clip). ctx has W, H, fps, dur, t0 and the kits:
  ctx.K = minikit (toy materials, wood, stage, aim, orbit, primitives), ctx.F = figkit (stick/chibi figures, poses).
Frames -> OUT_DIR/f00000.jpg ... (EVERY>1 renders every Nth frame and copies: stop-motion look).
"""
import sys, os, importlib.util, shutil, math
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
n = int(round(dur * fps)); last = None
for f in range(n):
    p = os.path.join(out, f"f{f:05d}.jpg")
    if every > 1 and f % every and last:
        shutil.copyfile(last, p); continue
    update(f / fps)
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    last = p
    if f % 30 == 0:
        print(f"frame {f}/{n}", flush=True)
