"""Tabletop Miniature kit for Blender (bpy, Blender 4.2+/5.x, EEVEE). Default route of the skill.
Same props and conventions as mini/kit.js. Story code is written in three.js-style coordinates
(x right, y UP, z toward the viewer); V(x, y, z) converts to Blender (x, -z, y). 1 unit = 1 cm (scale_length 0.01),
so real camera depth of field gives the miniature look on its own.
"""
import math, random
import bpy, bmesh
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view

W, H = 1080, 1920
def V(x, y, z): return Vector((x, -z, y))
def ease(u): u = min(max(u, 0), 1); return u * u * (3 - 2 * u)
def ease_out(u): u = min(max(u, 0), 1); return 1 - (1 - u) ** 3
def lerp(a, b, u): return a + (b - a) * u
def hexrgb(h): return tuple(((h >> s) & 255) / 255 for s in (16, 8, 0))
def srgb2lin(c): return tuple((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)

COL = None
def reset():
    global COL
    bpy.ops.wm.read_factory_settings(use_empty=True)
    COL = bpy.context.scene.collection

# ---------------------------------------------------------------- materials
_mats = {}
def toy(color, rough=0.45, metal=0.0, coat=0.35, emit=None, emit_k=0.0, name=None, unique=False):
    k = (color, rough, metal, coat, emit, emit_k)
    if k in _mats and not unique: return _mats[k]
    m = bpy.data.materials.new(name or f"toy_{color:06x}"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb2lin(hexrgb(color)), 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for n in ("Coat Weight", "Clearcoat"):
        if n in b.inputs: b.inputs[n].default_value = coat; break
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*srgb2lin(hexrgb(emit)), 1); b.inputs["Emission Strength"].default_value = emit_k
    if not unique: _mats[k] = m
    return m

def wood(color=0xb88456, scale=6.0, name="wood"):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = scale; wv.inputs["Distortion"].default_value = 6; wv.inputs["Detail"].default_value = 3
    ramp = nt.nodes.new("ShaderNodeValToRGB"); c = srgb2lin(hexrgb(color))
    ramp.color_ramp.elements[0].color = (*[v * 0.72 for v in c], 1); ramp.color_ramp.elements[1].color = (*c, 1)
    nt.links.new(wv.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.62; return m

def set_color(mat, color):
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*srgb2lin(color if isinstance(color, tuple) else hexrgb(color)), 1)

# ---------------------------------------------------------------- mesh primitives (bmesh, smooth shaded)
def _obj(name, bm, mat, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    me.materials.append(mat); o = bpy.data.objects.new(name, me); COL.objects.link(o); return o

def box_mesh(w, h, d, mat, name="box", bevel=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * w, -v.co.z * d, v.co.y * h))  # three-style sizes: w(x) h(up) d(depth)
    if bevel: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES")
    return _obj(name, bm, mat, smooth=bool(bevel))

def sphere_mesh(r, mat, name="sph", seg=20, ring=12, hemi=False, sz=1.0):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=ring, radius=r)
    if hemi: bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context="VERTS")
    for v in bm.verts: v.co.z *= sz
    return _obj(name, bm, mat)

def cyl_mesh(r, h, mat, name="cyl", seg=24, r2=None, axis="y"):
    """Cylinder/cone along three-style axis: 'y' up (Blender Z), 'x' along x."""
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    if axis == "x": bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Euler((0, math.pi / 2, 0)).to_matrix())
    return _obj(name, bm, mat, smooth=seg > 8)

def empty(name="grp", parent=None):
    o = bpy.data.objects.new(name, None); COL.objects.link(o)
    if parent: o.parent = parent
    return o

def place(o, x, y, z, parent=None, rot=None):
    if parent: o.parent = parent
    o.location = V(x, y, z)
    if rot is not None: o.rotation_euler = rot
    return o

# ---------------------------------------------------------------- stage
def stage(bg=0xf4e7d3, table=0xb98352, sun=(30, 60, 25)):
    sc = bpy.context.scene
    import os
    eng = os.environ.get("SHORTS_ENGINE")  # e.g. CYCLES on a machine without a GPU (EEVEE needs one)
    items = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    sc.render.engine = eng or ("BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in items else "BLENDER_EEVEE")
    if sc.render.engine == "CYCLES": sc.cycles.device = "CPU"; sc.cycles.samples = int(os.environ.get("SHORTS_SAMPLES", 24)); sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    sc.unit_settings.system = "METRIC"; sc.unit_settings.scale_length = 0.01
    try: sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
    except Exception: pass
    ee = sc.eevee
    for k, v in (("taa_render_samples", 24), ("use_shadows", True), ("use_raytracing", False)):
        if hasattr(ee, k): setattr(ee, k, v)
    wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
    bgn = wd.node_tree.nodes["Background"]; bgn.inputs[0].default_value = (*srgb2lin(hexrgb(bg)), 1); bgn.inputs[1].default_value = 0.55
    if table is None: t = None  # figure stories bring their own floor (cyc, room, shelf)
    else: t = box_mesh(2400, 1, 1200, wood(table, 0.6, "table"), "table"); t = t and setattr(t, "location", V(400, -0.5, 0))  # long desk: shots sit side by side along x
    s = bpy.data.lights.new("sun", "SUN"); s.energy = 5.5; s.angle = math.radians(3); s.color = srgb2lin(hexrgb(0xfff1dc))
    so = bpy.data.objects.new("sun", s); COL.objects.link(so); so.rotation_euler = (math.radians(40), 0, math.radians(35))
    f = bpy.data.lights.new("fill", "SUN"); f.energy = 0.6; f.color = srgb2lin(hexrgb(0xdfeaff)); f.use_shadow = False
    fo = bpy.data.objects.new("fill", f); COL.objects.link(fo); fo.rotation_euler = (math.radians(-50), 0, math.radians(200))
    cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); COL.objects.link(co); sc.camera = co
    cam.lens = 50; cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    cam.dof.use_dof = True; cam.dof.aperture_fstop = 2.0; cam.dof.aperture_blades = 7
    tgt = empty("focus"); cam.dof.focus_object = tgt
    return co, tgt

def fov_to_lens(fov_deg): return 18.0 / math.tan(math.radians(fov_deg) / 2)  # vertical fov with 36 mm sensor height

MINI = 0.012  # depth of field treats units as metres; scaling the f-stop by ~1/100 gives a toy-scale (cm) lens
def aim(co, tgt, pos, look, focus=None, fov=38, fstop=2.0):
    """fstop is the 'real' miniature f-stop (1.4 very shallow, 4 gentle)."""
    co.location = pos; d = (look - pos); co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    co.data.lens = fov_to_lens(fov); co.data.dof.aperture_fstop = max(0.001, fstop * MINI); tgt.location = focus if focus is not None else look

def orbit(target, dist, elev, azim):
    """Camera position around a three-style target (x, y, z tuple): elev/azim in degrees, azim 0 = in front (+z)."""
    e, a = math.radians(elev), math.radians(azim); x, y, z = target
    return V(x + dist * math.cos(e) * math.sin(a), y + dist * math.sin(e), z + dist * math.cos(e) * math.cos(a))

# ---------------------------------------------------------------- props (three-style parameters, same as kit.js)
SKIN = [0xf1c7a1, 0xd99a6c, 0xa86b45, 0x6e4529]
def worker(seed=1, shirt=None, hat=0xffc21a):
    r = random.Random(seed); g = empty(f"worker{seed}")
    sh = shirt if shirt is not None else [0x2f6fde, 0xe5533d, 0x2fa36b, 0xf08a24, 0x7a52d1][r.randrange(5)]
    legs = [place(sphere_mesh(0.18, toy(0x34405a), "leg", 10, 8, sz=2.6), x, 0.45, 0, g) for x in (-0.22, 0.22)]
    body = place(sphere_mesh(0.38, toy(sh), "body", 16, 10, sz=1.55), 0, 1.25, 0, g)
    head = place(sphere_mesh(0.33, toy(SKIN[r.randrange(4)], 0.6), "head", 16, 12), 0, 1.98, 0, g)
    place(sphere_mesh(0.36, toy(hat, 0.3), "helm", 16, 8, hemi=True), 0, 2.04, 0, g)
    place(cyl_mesh(0.44, 0.05, toy(hat, 0.3), "brim", 16), 0, 2.05, 0, g)
    arms = [place(sphere_mesh(0.13, toy(sh), "arm", 10, 8, sz=2.6), x, 1.3, 0, g) for x in (-0.46, 0.46)]
    g["phase"] = r.random() * 6.28; g["parts"] = [o.name for o in legs + arms]
    return g

def anim_worker(g, t, walk=0, work=0, cheer=0):
    l0, l1, a0, a1 = [bpy.data.objects[n] for n in g["parts"]]; p = t * 9 + g["phase"]
    l0.rotation_euler.x = math.sin(p) * 0.6 * walk; l1.rotation_euler.x = -math.sin(p) * 0.6 * walk
    a0.rotation_euler.x = -math.sin(p) * 0.5 * walk + math.sin(p * 0.8) * 0.9 * work + 2.6 * cheer
    a1.rotation_euler.x = math.sin(p) * 0.5 * walk + math.sin(p * 0.8 + 1) * 0.9 * work + 2.6 * cheer
    g.location.z = g.get("baseZ", 0) + abs(math.sin(p)) * 0.08 * walk + abs(math.sin(t * 7 + g["phase"])) * 0.25 * cheer

def mound(color, r=4, h=2.5, seed=1, rough=0.95, metal=0.0):
    rr = random.Random(seed); o = sphere_mesh(r, toy(color, rough, metal, coat=0), "mound", 36, 18, hemi=True)
    for v in o.data.vertices: v.co.z *= h / r * (0.92 + rr.random() * 0.16)
    return o

def box(w, h, d, color, rough=0.5, bevel=0.08):
    o = box_mesh(w, h, d, toy(color, rough), "box", bevel=bevel)
    for v in o.data.vertices: v.co.z += h / 2  # sits on the table like kit.js
    return o

def building(w, h, d, color, roof=0x8a3b2e):
    g = empty("building"); box(w, h, d, color, 0.7).parent = g
    rf = cyl_mesh(max(w, d) * 0.74, h * 0.45, toy(roof, 0.6), "roof", 4, r2=0.0); rf.parent = g
    rf.location = V(0, h + h * 0.22, 0); rf.rotation_euler = (0, 0, math.pi / 4); rf.scale = (w / max(w, d), d / max(w, d), 1)
    for i in range(int(w // 1.6)):
        wn = box(0.7, 0.9, 0.05, 0x2b3a55, 0.2, 0); wn.parent = g; wn.location = V(-w / 2 + 1 + i * 1.6, h * 0.55 - 0.45, d / 2 + 0.03)
    return g

def tree(seed=1, s=1.0):
    r = random.Random(seed); g = empty("tree")
    place(cyl_mesh(0.25 * s, 2 * s, toy(0x7a5233), "trunk", 10), 0, s, 0, g)
    place(sphere_mesh(1.4 * s, toy([0x4caf50, 0x3f9b46, 0x6cbf4a][r.randrange(3)], 0.8), "crown", 14, 10, sz=1.15), 0, 2.6 * s, 0, g)
    return g

def kiln():
    g = empty("kiln"); box(8, 6, 6, 0xb5563c, 0.9).parent = g
    door = box(3.2, 3, 0.1, 0xff8a2a, 0.3, 0); door.parent = g; door.location = V(0, 0.1, 3.05)
    door.data.materials[0] = toy(0xff8a2a, 0.3, emit=0xff6a10, emit_k=6.0, unique=True, name="kilndoor")
    place(cyl_mesh(0.8, 5, toy(0x8c3f2e), "chimney"), 2.5, 8, -1.5, g)
    li = bpy.data.lights.new("kglow", "POINT"); li.energy = 900; li.color = srgb2lin(hexrgb(0xff7a20)); lo = bpy.data.objects.new("kglow", li); COL.objects.link(lo); place(lo, 0, 2, 4.5, g)
    g["door"] = door.name; return g

def smoke(n=6, seed=2, color=0xf2f2f2):
    r = random.Random(seed); g = empty("smoke"); g["puffs"] = []
    m = toy(color, 1.0, coat=0, unique=True, name="smoke");
    puffs = []
    for i in range(n):
        p = sphere_mesh(0.7 + r.random(), m, "puff", 12, 8); p.parent = g; p["o"] = r.random(); puffs.append(p.name)
    g["puffs"] = puffs; return g

def tick_smoke(g, t):
    n = len(g["puffs"])
    for i, name in enumerate(g["puffs"]):
        p = bpy.data.objects[name]; u = (t * 0.25 + p["o"] + i / n) % 1
        p.location = V(math.sin(i * 2 + t) * 0.8 * u, u * 9, 0); s = 0.5 + u * 1.4; p.scale = (s * (1 - u * 0.6),) * 3

def conveyor(length=20, w=3):
    g = empty("conveyor"); box(length, 1.2, w + 0.4, 0x5c6470, 0.5).parent = g
    m = bpy.data.materials.new("belt"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_profile = "SAW"; wv.inputs["Scale"].default_value = 3; rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (0.02, 0.022, 0.026, 1); rp.color_ramp.elements[1].color = (0.05, 0.055, 0.065, 1); rp.color_ramp.interpolation = "CONSTANT"
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"]); nt.links.new(wv.outputs["Fac"], rp.inputs["Fac"]); nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    belt = box_mesh(length, 0.04, w, m, "belt"); belt.parent = g; belt.location = V(0, 1.22, 0); g["map"] = (m.name, mp.name)
    for i in range(4): lg = box(0.4, 1.2, 0.4, 0x3a3f47, 0.5, 0); lg.parent = g; lg.location = V(-length / 2 + 1 + i * (length - 2) / 3, 0, w / 2)
    return g

def tick_conveyor(g, t, speed=1.0):
    m, mp = g["map"]; bpy.data.materials[m].node_tree.nodes[mp].inputs["Location"].default_value[0] = -t * speed * 0.5

def slat(length=12, w=4, h=0.5, grooves=8, color=0xd9a066):
    g = empty("slat"); b = box_mesh(length, h, w, wood(color, 9, "cedar"), "slatbody", 0.03); b.parent = g; b.location = V(0, h / 2, 0)
    for i in range(grooves):
        z = -w / 2 + (i + 0.5) * w / grooves; gr = cyl_mesh(0.17, length, toy(0x9c6a3c, 0.9), "groove", 12, axis="x"); gr.parent = g
        gr.location = V(0, h + 0.001, z); gr.scale = (1, 1, 0.35)
    return g

def pencil(length=30, r=1.0, color=0xf5c400, eraser=True):
    """Hexagonal pencil along +x: body, cedar cone, graphite tip, silver ferrule, pink eraser. g['body'] = body name."""
    g = empty("pencil"); body = cyl_mesh(r, length, toy(color, 0.35, unique=True, name="pbody"), "pbody", 6, axis="x"); body.parent = g
    body.data.polygons.foreach_set("use_smooth", [False] * len(body.data.polygons))
    cone = cyl_mesh(r * 0.98, r * 3.2, toy(0xe2b07a, 0.8), "pcone", 6, r2=0.0, axis="x"); cone.parent = g; cone.location = V(length / 2 + r * 1.6, 0, 0)
    tip = cyl_mesh(r * 0.32, r * 1.0, toy(0x2a2a2e, 0.3), "ptip", 12, r2=0.0, axis="x"); tip.parent = g; tip.location = V(length / 2 + r * 2.7, 0, 0)
    if eraser:
        fe = cyl_mesh(r * 1.02, r * 1.6, toy(0xc9ccd2, 0.25, metal=0.9), "ferrule", 24, axis="x"); fe.parent = g; fe.location = V(-length / 2 - r * 0.8, 0, 0)
        er = cyl_mesh(r * 0.96, r * 1.6, toy(0xf29aa8, 0.8), "eraser", 24, axis="x"); er.parent = g; er.location = V(-length / 2 - r * 2.4, 0, 0)
    g["body"] = body.name; return g

def hand(skin=0xf0c09a):
    m = toy(skin, 0.7, coat=0.1); g = empty("hand")
    palm = box_mesh(9, 2.6, 9, m, "palm", bevel=1.0); palm.parent = g
    g["fingers"] = []
    for i in range(4):
        f = empty("finger", g); f.location = V(4.2, 0, -3.3 + i * 2.2)
        s = sphere_mesh(1.0, m, "fseg", 14, 10); s.parent = f; s.location = V(3.4, 0, 0); s.scale = ((6 - abs(i - 1.5) * 0.8) / 2 + 1, 1, 1)
        g["fingers"] = list(g["fingers"]) + [f.name]
    th = empty("thumb", g); th.location = V(1.5, 0, 4.4); th.rotation_euler = (0, 0, -0.7)
    ts = sphere_mesh(1.1, m, "tseg", 14, 10); ts.parent = th; ts.location = V(2.6, 0, 0); ts.scale = (3.0, 1, 1); g["thumb"] = th.name
    return g

def curl(g, u):
    for n in g["fingers"]: bpy.data.objects[n].rotation_euler = (0, 1.3 * u, 0)
    bpy.data.objects[g["thumb"]].rotation_euler = (0, 0.6 * u, -0.7)

# ---------------------------------------------------------------- subjects
def screen_box(objs, co):
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); xs, ys = [], []
    for o in objs:
        stack = [o] + list(o.children_recursive)
        for ob in stack:
            if ob.type != "MESH" or ob.hide_render: continue
            for c in ob.bound_box:
                p = world_to_camera_view(sc, co, ob.matrix_world @ Vector(c))
                if p.z > 0: xs.append(p.x * W); ys.append((1 - p.y) * H)
    if not xs: return None
    b = [max(0, min(xs)), max(0, min(ys)), min(W, max(xs)), min(H, max(ys))]
    return b if b[2] > b[0] and b[3] > b[1] else None
