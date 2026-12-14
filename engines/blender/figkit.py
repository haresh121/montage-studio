"""Figure kit (Blender): jointed characters built from primitives, in 8 looks, posed by joint angles.

Bodies:  "stick" (adult stick proportions, ~10 units tall)  |  "chibi" (figurine: big head, ~6 units tall)
Looks:   stickman  - "glossy" (white toy plastic), "wood" (artist mannequin), "flat" (2.5D black stick figure), "clay"
         figurine  - "vinyl" (designer toy), "clay" (plasticine), "felt" (plush), "porcelain" (painted ceramic)
Joints (empties; rotate in DEGREES with pose()):
  root, hips, spine, neck, head, shoulder_L/R, elbow_L/R, thigh_L/R, knee_L/R
Axis rules (figure faces the viewer = -Y in Blender): X rotation = swing forward(-)/back(+); Y rotation = sideways
(left limbs out = negative, right limbs out = positive); Z = twist. Knees bend with +X, elbows bend with -X.
Built on minikit.py (V(), toy(), primitives). Coordinates for placing figures are three-style via V().
"""
import math, random
import bpy, bmesh
from mathutils import Vector
import minikit as K
from minikit import V, hexrgb, srgb2lin

# ---------------------------------------------------------------- materials per look
def _bsdf(m): return m.node_tree.nodes["Principled BSDF"]
def mat_for(look, color, part="body"):
    """Material for a body part in a look. color: hex int."""
    k = f"{look}_{part}_{color:06x}"
    if k in bpy.data.materials: return bpy.data.materials[k]
    m = bpy.data.materials.new(k); m.use_nodes = True; b = _bsdf(m); nt = m.node_tree
    b.inputs["Base Color"].default_value = (*srgb2lin(hexrgb(color)), 1)
    def setin(name, v):
        if name in b.inputs: b.inputs[name].default_value = v
    def bump(scale, strength, detail=4.0):
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength
        nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    if look == "glossy": setin("Roughness", 0.22); setin("Coat Weight", 1.0); setin("Coat Roughness", 0.08)
    elif look == "wood":
        w = K.wood(color, 14.0, k + "_w"); bpy.data.materials.remove(m); w.name = k; return w
    elif look == "flat":
        nt.nodes.remove(b); em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*srgb2lin(hexrgb(color)), 1)
        nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    elif look == "clay": setin("Roughness", 0.78); setin("Coat Weight", 0.0); bump(38.0, 0.22, 6.0); setin("Subsurface Weight", 0.05)
    elif look == "vinyl": setin("Roughness", 0.42); setin("Coat Weight", 0.25); setin("Coat Roughness", 0.35)
    elif look == "felt": setin("Roughness", 1.0); setin("Sheen Weight", 1.0); setin("Sheen Roughness", 0.4); bump(420.0, 0.35, 2.0)
    elif look == "porcelain": setin("Roughness", 0.08); setin("Coat Weight", 1.0); setin("Coat Roughness", 0.02); setin("Subsurface Weight", 0.08)
    return m

STEP = {"clay": 12, "felt": 12}  # stop-motion looks render on twos (12 unique poses per second)
DEFAULT_COLORS = {
    "glossy": dict(body=0xf4f4f2, joint=0xe9e9e6, head=0xf7f7f5),
    "wood": dict(body=0xd9b27c, joint=0xb88a55, head=0xdcb683),
    "flat": dict(body=0x141418, joint=0x141418, head=0xffffff),
    "clay": dict(body=0x5a8bd6, joint=0x4a78c0, head=0xf0c49a),
    "vinyl": dict(body=0x7cc6c0, joint=0x7cc6c0, head=0xf6d8bd, hair=0x3b2a2a, shoe=0xf26d5b),
    "felt": dict(body=0xd98b6a, joint=0xd98b6a, head=0xe8b48f, hair=0x6b4a3a, shoe=0x5a6b8c),
    "porcelain": dict(body=0xf6f4ef, joint=0xf6f4ef, head=0xfbf8f2, paint=0x2d55a8, gold=0xd4a548),
}

# ---------------------------------------------------------------- geometry helpers
def seg(look, r0, r1, length, mat, name):
    """Limb segment hanging DOWN from its joint (local -Z), with a round end."""
    if look == "wood":  # tapered ellipsoid segment, like an artist mannequin
        o = K.sphere_mesh(1.0, mat, name, 20, 12); o.scale = (max(r0, r1) * 1.25, max(r0, r1) * 1.25, length / 2 * 0.98)
        o.location = (0, 0, -length / 2); return o
    o = K.cyl_mesh(r0, length, mat, name, 20, r2=r1); o.location = (0, 0, -length / 2)
    return o

def ball(r, mat, name, parent, z=0.0):
    b = K.sphere_mesh(r, mat, name, 18, 12); b.parent = parent; b.location = (0, 0, z); return b

def joint(name, parent, loc):
    e = K.empty(name, parent); e.location = loc; e.empty_display_size = 0.3; return e

# ---------------------------------------------------------------- the figure
PROP = {
    "stick": dict(leg=(2.3, 2.2), arm=(1.75, 1.6), torso=3.1, neck=0.35, head=0.95, hipw=0.42, shw=0.7, r=0.2, foot=0.32),
    "chibi": dict(leg=(0.75, 0.7), arm=(0.85, 0.75), torso=1.75, neck=0.1, head=1.55, hipw=0.38, shw=0.62, r=0.3, foot=0.36),
}

def figure(name, look="glossy", body=None, colors=None, face=None, accessory=None, scale=1.0, seed=1):
    """Build a figure; returns its root empty. Root sits on the floor at the feet.
    face: None (auto: chibi looks + flat get faces), True/False. accessory: 'cap', 'bow', 'hair', 'ears', None."""
    body = body or ("chibi" if look in ("vinyl", "felt", "porcelain") or (look == "clay" and seed % 2 == 0 and False) else "stick")
    P = PROP[body]; C = dict(DEFAULT_COLORS.get(look, DEFAULT_COLORS["glossy"])); C.update(colors or {})
    r = P["r"] * (0.45 if look == "flat" else 1.0) * (1.25 if look == "clay" else 1.0)
    mb, mj, mh = mat_for(look, C["body"]), mat_for(look, C["joint"], "joint"), mat_for(look, C["head"], "head")
    leg_len = sum(P["leg"]); root = K.empty(name); root["look"] = look; root["body"] = body; root["parts"] = {}
    hips = joint("hips", root, (0, 0, leg_len + P["foot"] * 0.5)); J = {"root": root, "hips": hips}
    spine = joint("spine", hips, (0, 0, 0)); J["spine"] = spine
    if body == "stick":
        t = seg(look, r * 1.05, r * (1.25 if look == "wood" else 1.05), P["torso"], mb, "torso"); t.parent = spine; t.location = (0, 0, P["torso"] / 2); t.rotation_euler = (math.pi, 0, 0)
        if look == "wood": t.scale = (r * 2.2, r * 1.6, P["torso"] / 2 * 0.98)
    else:  # chibi: rounded pear-shaped body
        t = K.sphere_mesh(1.0, mb, "torso", 24, 16); t.parent = spine; t.scale = (P["shw"] * 1.25, P["shw"] * 1.0, P["torso"] / 2); t.location = (0, 0, P["torso"] / 2)
    neck = joint("neck", spine, (0, 0, P["torso"] + P["neck"])); J["neck"] = neck
    if body == "stick" and look != "flat": ball(r * 1.1, mj, "neckball", spine, P["torso"] + P["neck"] * 0.3)
    head = joint("head", neck, (0, 0, 0)); J["head"] = head
    hr = P["head"]
    if look == "flat":  # 2.5D: white disc with a black ring, facing the camera (billboarded by update)
        d = K.cyl_mesh(hr, 0.04, mat_for("flat", 0xffffff, "headfill"), "headdisc", 40); d.parent = head; d.location = (0, 0, hr); d.rotation_euler = (math.pi / 2, 0, 0)
        ring = K.cyl_mesh(hr + 0.12, 0.03, mat_for("flat", C["body"], "ring"), "headring", 40); ring.parent = head; ring.location = (0, 0.02, hr); ring.rotation_euler = (math.pi / 2, 0, 0)
        root["billboard"] = head.name
    elif look == "wood":
        h = K.sphere_mesh(1.0, mh, "head", 24, 16); h.parent = head; h.scale = (hr * 0.82, hr * 0.9, hr * 1.12); h.location = (0, 0, hr * 1.05)
    else:
        h = K.sphere_mesh(hr, mh, "head", 28, 20); h.parent = head; h.location = (0, 0, hr * (0.95 if body == "chibi" else 1.0))
        if body == "chibi": h.scale = (1.06, 1.0, 0.96)
    want_face = face if face is not None else (body == "chibi" or look in ("flat", "clay"))
    if want_face: _face(root, head, look, body, hr, C)
    if accessory: _accessory(root, head, look, accessory, hr, C)
    for s, sx in (("L", 1), ("R", -1)):
        sh = joint(f"shoulder_{s}", spine, (sx * P["shw"], 0, P["torso"] * (0.92 if body == "stick" else 0.78))); J[f"shoulder_{s}"] = sh
        if look in ("glossy", "wood", "clay") and body == "stick": ball(r * 1.15, mj, "sball", sh)
        ua = seg(look, r, r * 0.92, P["arm"][0], mb, f"uarm_{s}"); ua.parent = sh
        el = joint(f"elbow_{s}", sh, (0, 0, -P["arm"][0])); J[f"elbow_{s}"] = el
        if look in ("glossy", "wood") and body == "stick": ball(r * 1.05, mj, "eball", el)
        fa = seg(look, r * 0.92, r * 0.85, P["arm"][1], mb, f"farm_{s}"); fa.parent = el
        hand_r = r * (1.35 if body == "stick" else 1.25); hm = mh if body == "chibi" else mb
        ball(hand_r, hm, f"hand_{s}", el, -P["arm"][1] - hand_r * 0.4)
        th = joint(f"thigh_{s}", hips, (sx * P["hipw"], 0, 0)); J[f"thigh_{s}"] = th
        if look in ("glossy", "wood") and body == "stick": ball(r * 1.2, mj, "hball", th)
        tl = seg(look, r * 1.08, r, P["leg"][0], mb, f"thighm_{s}"); tl.parent = th
        kn = joint(f"knee_{s}", th, (0, 0, -P["leg"][0])); J[f"knee_{s}"] = kn
        if look in ("glossy", "wood") and body == "stick": ball(r * 1.05, mj, "kball", kn)
        sl = seg(look, r, r * 0.9, P["leg"][1], mb, f"shin_{s}"); sl.parent = kn
        fm = mat_for(look, C.get("shoe", C["body"]), "shoe")
        ft = K.sphere_mesh(1.0, fm, f"foot_{s}", 16, 10); ft.parent = kn; ft.scale = (P["foot"] * 0.9, P["foot"] * 1.6, P["foot"] * 0.6)
        ft.location = (0, -P["foot"] * 0.6, -P["leg"][1] - P["foot"] * 0.2)
    root["joints"] = {k: v.name for k, v in J.items()}
    root.scale = (scale, scale, scale)
    return root

def _face(root, head, look, body, hr, C):
    cz = hr * (0.95 if body == "chibi" else 1.0); fy = -hr * (0.93 if look != "flat" else -0.0)
    if look == "flat": fy = -0.06
    eye_m = mat_for(look if look == "flat" else "glossy", 0x16161c, "eye"); hl = mat_for("flat", 0xffffff, "hilite")
    names = []
    for sx in (-1, 1):
        ex, ez = sx * hr * (0.36 if body == "chibi" else 0.32), cz + hr * (0.05 if body == "chibi" else 0.12)
        if look == "flat":
            e = K.cyl_mesh(hr * 0.1, 0.02, eye_m, "eye", 20); e.rotation_euler = (math.pi / 2, 0, 0); e.parent = head; e.location = (ex, -0.08, ez)
        else:
            er = hr * (0.17 if body == "chibi" else 0.1)
            e = K.sphere_mesh(er, eye_m, "eye", 16, 12); e.parent = head; e.scale = (0.85, 0.45, 1.15)
            ey = -math.sqrt(max(hr ** 2 - ex ** 2 - (ez - cz) ** 2, 0.01)) + er * 0.15; e.location = (ex, ey, ez)
            if body == "chibi":
                h = K.sphere_mesh(er * 0.32, hl, "hilite", 10, 8); h.parent = e; h.location = (er * 0.3, -er * 0.55, er * 0.35)
        names.append(e.name)
    root["eyes"] = names
    # mouth: dark ellipsoid; scale z opens it while talking
    mm = mat_for("glossy" if look != "flat" else "flat", 0x3a1d1d if look != "flat" else 0x16161c, "mouth")
    mz = cz - hr * (0.38 if body == "chibi" else 0.42)
    if look == "flat":
        m = K.cyl_mesh(hr * 0.16, 0.02, mm, "mouth", 20); m.rotation_euler = (math.pi / 2, 0, 0); m.parent = head; m.location = (0, -0.08, mz)
    else:
        m = K.sphere_mesh(hr * 0.13, mm, "mouth", 16, 10); m.parent = head
        m.location = (0, -math.sqrt(max(hr ** 2 - (mz - cz) ** 2, 0.01)) + 0.02, mz)
    m.scale = (1.4, 0.4, 0.25); root["mouth"] = m.name
    if body == "chibi" and look in ("vinyl", "felt", "clay"):  # blush
        bl = mat_for(look, 0xf09a9a, "blush")
        for sx in (-1, 1):
            b = K.sphere_mesh(hr * 0.1, bl, "blush", 12, 8); b.parent = head; b.scale = (1.3, 0.3, 0.7)
            bx, bz = sx * hr * 0.58, cz - hr * 0.18; b.location = (bx, -math.sqrt(max(hr ** 2 - bx ** 2 - (bz - cz) ** 2, 0.01)) + 0.03, bz)

def _accessory(root, head, look, kind, hr, C):
    cz = hr * 0.95
    if kind == "hair":
        hm = mat_for(look, C.get("hair", 0x3b2a2a), "hair"); h = K.sphere_mesh(hr * 1.04, hm, "hair", 28, 16, hemi=True)
        h.parent = head; h.location = (0, 0.08, cz + hr * 0.22); h.scale = (1.0, 1.0, 0.8)
        f = K.sphere_mesh(hr * 0.42, hm, "fringe", 16, 10); f.parent = head; f.location = (hr * 0.22, -hr * 0.62, cz + hr * 0.78); f.scale = (1.5, 0.55, 0.45)
    elif kind == "cap":
        cm = mat_for(look, C.get("shoe", 0xf26d5b), "cap"); c = K.sphere_mesh(hr * 1.03, cm, "cap", 28, 14, hemi=True); c.parent = head; c.location = (0, 0, cz + hr * 0.12)
        b = K.cyl_mesh(hr * 0.7, 0.08, cm, "brim", 24); b.parent = head; b.location = (0, -hr * 0.8, cz + hr * 0.25); b.scale = (1, 0.8, 1)
    elif kind == "ears":
        em = mat_for(look, C["head"], "ear")
        for sx in (-1, 1):
            e = K.sphere_mesh(hr * 0.35, em, "ear", 16, 10); e.parent = head; e.location = (sx * hr * 0.62, 0, cz + hr * 0.85); e.scale = (0.7, 0.35, 1.2)
    elif kind == "bow":
        bm = mat_for(look, C.get("paint", 0xe0566b), "bow")
        for sx in (-1, 1):
            b = K.sphere_mesh(hr * 0.28, bm, "bow", 14, 10); b.parent = head; b.location = (sx * hr * 0.3, -hr * 0.1, cz + hr * 0.98); b.scale = (1.2, 0.5, 0.8)

# ---------------------------------------------------------------- posing
D = math.radians
POSES = {  # joint: (x, y, z) degrees; unspecified joints go to 0
    "stand": {"shoulder_L": (0, -6, 0), "shoulder_R": (0, 6, 0)},
    "wave": {"shoulder_L": (0, -6, 0), "shoulder_R": (0, 150, 0), "elbow_R": (0, -25, 0), "head": (0, 0, 8)},
    "point": {"shoulder_R": (-85, 10, 0), "shoulder_L": (0, -6, 0), "head": (0, 0, -10)},
    "think": {"shoulder_R": (-40, 18, 0), "elbow_R": (-130, 0, 0), "shoulder_L": (-25, -10, 0), "elbow_L": (-90, 0, 20), "head": (8, 10, 0)},
    "shrug": {"shoulder_L": (-10, -45, 0), "elbow_L": (-80, 0, -30), "shoulder_R": (-10, 45, 0), "elbow_R": (-80, 0, 30), "head": (0, 8, 0)},
    "cheer": {"shoulder_L": (0, -160, 0), "shoulder_R": (0, 160, 0), "elbow_L": (0, 15, 0), "elbow_R": (0, -15, 0), "head": (-12, 0, 0)},
    "sad": {"spine": (14, 0, 0), "neck": (18, 0, 0), "shoulder_L": (5, -3, 0), "shoulder_R": (5, 3, 0)},
    "sit": {"thigh_L": (-90, 0, 0), "thigh_R": (-90, 0, 0), "knee_L": (90, 0, 0), "knee_R": (90, 0, 0), "shoulder_L": (-20, -5, 0), "shoulder_R": (-20, 5, 0), "elbow_L": (-40, 0, 0), "elbow_R": (-40, 0, 0)},
    "talk": {"shoulder_R": (-30, 12, 0), "elbow_R": (-70, 0, 0), "shoulder_L": (0, -8, 0)},
    "hug": {"shoulder_L": (-70, -10, 0), "shoulder_R": (-70, 10, 0), "elbow_L": (-60, 0, 40), "elbow_R": (-60, 0, -40)},
    "dance": {"shoulder_L": (0, -120, 0), "elbow_L": (0, 40, 0), "shoulder_R": (-30, 40, 0), "elbow_R": (-90, 0, 0), "thigh_L": (-35, 0, 0), "knee_L": (60, 0, 0), "spine": (0, 8, 0), "head": (0, -10, 0)},
    "fall": {"spine": (-10, 0, 0), "shoulder_L": (0, -120, 0), "shoulder_R": (0, 130, 0), "thigh_L": (-40, 0, 0), "thigh_R": (20, 0, 0), "knee_R": (50, 0, 0)},
    "run": {"thigh_L": (-55, 0, 0), "knee_L": (70, 0, 0), "thigh_R": (35, 0, 0), "knee_R": (95, 0, 0), "shoulder_L": (50, 0, 0), "elbow_L": (-80, 0, 0), "shoulder_R": (-60, 0, 0), "elbow_R": (-90, 0, 0), "spine": (-12, 0, 0)},
}

def _set(root, pose):
    J = root["joints"]; obj = bpy.data.objects; chibi = root["body"] == "chibi"
    for key, nm in J.items():
        if key in ("root", "hips"): continue
        x, y, z = pose.get(key, (0, 0, 0))
        if chibi and key.startswith("shoulder"): y = max(-115, min(115, y))  # big heads: raised arms would go into the head
        obj[nm].rotation_euler = (D(x), D(y), D(z))

def mixpose(a, b, u):
    """Blend two poses (dicts or names) by u (0..1, eased)."""
    a = POSES[a] if isinstance(a, str) else a; b = POSES[b] if isinstance(b, str) else b; u = K.ease(u)
    keys = set(a) | set(b); return {k: tuple(a.get(k, (0, 0, 0))[i] + (b.get(k, (0, 0, 0))[i] - a.get(k, (0, 0, 0))[i]) * u for i in range(3)) for k in keys}

def walkpose(t, speed=1.0, amp=1.0):
    p = t * 7.5 * speed; s = math.sin(p)
    return {"thigh_L": (-28 * s * amp, 0, 0), "thigh_R": (28 * s * amp, 0, 0), "knee_L": (max(0, -45 * math.sin(p - 0.9)) * amp, 0, 0),
            "knee_R": (max(0, 45 * math.sin(p - 0.9)) * amp, 0, 0), "shoulder_L": (22 * s * amp, -6, 0), "shoulder_R": (-22 * s * amp, 6, 0),
            "elbow_L": (-15 * amp, 0, 0), "elbow_R": (-15 * amp, 0, 0), "spine": (-3 * amp, 0, 4 * s * amp)}

def addpose(a, b):
    keys = set(a) | set(b); return {k: tuple(a.get(k, (0, 0, 0))[i] + b.get(k, (0, 0, 0))[i] for i in range(3)) for k in keys}

def pose(root, p, t=0.0, idle=True):
    """Apply a pose (name or dict). idle adds breathing + slight sway so figures are never frozen."""
    p = POSES[p] if isinstance(p, str) else dict(p)
    if idle:
        b = math.sin(t * 2.2 + root.get("seed", 0)) * 2.0
        p = addpose(p, {"spine": (b * 0.6, 0, 0), "neck": (-b * 0.4, 0, b * 0.8), "shoulder_L": (0, -abs(b) * 0.5, 0), "shoulder_R": (0, abs(b) * 0.5, 0)})
    _set(root, p)

def walk_bob(root, t, speed=1.0, amp=1.0, base_z=0.0):
    """Hips bob for walking; call after placing root."""
    hips = bpy.data.objects[root["joints"]["hips"]]; P = PROP[root["body"]]
    hips.location.z = sum(P["leg"]) + P["foot"] * 0.5 + abs(math.sin(t * 7.5 * speed)) * 0.12 * amp * (1 if root["body"] == "stick" else 0.6)

def face(root, t, talk=0.0, blink_seed=0, mood="neutral"):
    """Blink every few seconds; talk (0..1) opens the mouth; mood 'happy'/'sad' shapes it."""
    obj = bpy.data.objects
    if "eyes" in root.keys():
        ph = (t + blink_seed * 0.37) % 3.7; k = 0.12 if ph < 0.12 else 1.0
        for n in root["eyes"]:
            e = obj[n]; base = (0.85, 0.45, 1.15) if root["look"] != "flat" else (1, 1, 1)
            e.scale = (base[0], base[1], base[2] * k) if root["look"] != "flat" else (1, 1, k)
    if "mouth" in root.keys():
        m = obj[root["mouth"]]; o = max(0.0, min(1.0, talk))
        w = 1.4 if mood != "happy" else 1.8
        m.scale = (w * (1 - 0.25 * o), 0.4, 0.25 + 1.1 * o) if root["look"] != "flat" else (w * 0.8, 1, 0.4 + 1.2 * o)

def billboard(root, cam):
    """2.5D look: keep the head disc facing the camera."""
    if "billboard" not in root.keys(): return
    h = bpy.data.objects[root["billboard"]]; mw = h.parent.matrix_world.to_translation()
    d = (cam.location - mw); yaw = math.atan2(d.x, -d.y)
    h.rotation_euler = (0, 0, yaw - h.parent.matrix_world.to_euler().z)

def place_fig(root, x, y, z, facing_deg=0.0):
    """Stand a figure at three-style (x, y, z); facing 0 = toward the viewer, 90 = toward +x."""
    root.location = V(x, y, z); root.rotation_euler = (0, 0, math.radians(facing_deg))

def head_point(root):
    """World position just above the head (for speech bubble anchors)."""
    h = bpy.data.objects[root["joints"]["head"]]; P = PROP[root["body"]]
    return h.matrix_world @ Vector((0, 0, P["head"] * 2.25))

# ---------------------------------------------------------------- sets
def cyc(color=0xf1ece4, radius=40, width=400, height=120, z_back=-60):
    """Seamless photo-studio backdrop (floor curving up into a wall) - the default stickman stage."""
    bm = bmesh.new(); m = K.toy(color, 0.9, coat=0)
    prof = [(0, 0, 200)] + [(0, radius - radius * math.cos(a), -radius * math.sin(a) + 0) for a in [i * math.pi / 2 / 12 for i in range(13)]] + [(0, radius + height, -radius)]
    # profile in (unused, up, depth): from floor at z=+200 toward the back, curving up at the back
    pts = [(p[2], p[1]) for p in prof]  # (depth z three-style, height y)
    vs = []
    for x in (-width / 2, width / 2):
        vs.append([bm.verts.new(V(x, y, z_back + z)) for z, y in pts])
    for i in range(len(pts) - 1):
        bm.faces.new((vs[0][i], vs[1][i], vs[1][i + 1], vs[0][i + 1]))
    o = K._obj("cyc", bm, m); return o

def room(wall=0xe9dcc8, floor=0x9c7650, w=60, d=40, h=36):
    """Three-wall room (back + left + right) with a wooden floor, open toward the camera."""
    g = K.empty("room"); fl = K.box_mesh(w, 1, d, K.wood(floor, 4, "floor"), "floor"); fl.parent = g; fl.location = V(0, -0.5, -d / 2 + 10)
    for (x, z, ww, dd) in ((0, -d + 10, w, 1), (-w / 2, -d / 2 + 10, 1, d), (w / 2, -d / 2 + 10, 1, d)):
        b = K.box(ww, h, dd, wall, 0.9, 0); b.parent = g; b.location = V(x, 0, z)
    return g

def shelf(color=0x8a5a3c, w=70, depth=10, y=0.0, back=True):
    """A long bookshelf board seen from the front (figurines stand on it); a back panel behind."""
    g = K.empty("shelf"); b = K.box_mesh(w, 1.2, depth, K.wood(color, 6, "shelfwood"), "board"); b.parent = g; b.location = V(0, y - 0.6, 0)
    if back: bk = K.box_mesh(w, 60, 1, K.toy(0x3a3240, 0.9, coat=0), "back"); bk.parent = g; bk.location = V(0, y + 29, -depth / 2 - 0.5)
    return g

def books(x0, y, z, n=8, seed=3, h=(9, 13)):
    r = random.Random(seed); g = K.empty("books"); x = x0
    for i in range(n):
        bw = r.uniform(1.2, 2.2); bh = r.uniform(*h); c = r.choice([0xb5483f, 0x2f5c8a, 0xd9a441, 0x3f7a5a, 0x7a4b8c, 0xe2ddd0])
        b = K.box(bw, bh, 7, c, 0.6, 0.05); b.parent = g; b.location = V(x + bw / 2, y, z); x += bw + 0.08
    return g

def night_window(x, y, z, w=26, h=34, moon=True):
    """A window in the back wall with a night sky and moon; lights the scene with cool moonlight."""
    g = K.empty("window"); sky = K.box_mesh(w, h, 0.2, K.toy(0x1b2a55, 0.9, coat=0, emit=0x2a3f7a, emit_k=1.4), "sky"); sky.parent = g; sky.location = V(0, h / 2, 0)
    if moon: mo = K.sphere_mesh(2.6, K.toy(0xfff3c4, 0.5, emit=0xfff3c4, emit_k=8.0), "moon", 20, 12); mo.parent = g; mo.location = V(w * 0.25, h * 0.75, 0.3)
    for (bx, by, bw, bh) in ((0, -0.8, w + 3, 1.6), (0, h + 0.8, w + 3, 1.6), (-w / 2 - 0.8, h / 2, 1.6, h + 3), (w / 2 + 0.8, h / 2, 1.6, h + 3), (0, h / 2, 0.9, h), (0, h / 2, w, 0.9)):
        fr = K.box_mesh(bw, bh, 1.2, K.toy(0xece6dc, 0.6), "frame"); fr.parent = g; fr.location = V(bx, by, 0.4)
    li = bpy.data.lights.new("moonlight", "AREA"); li.energy = 2500; li.size = w; li.color = srgb2lin(hexrgb(0xa9c4ff))
    lo = bpy.data.objects.new("moonlight", li); K.COL.objects.link(lo); lo.parent = g; lo.location = V(0, h / 2, 6); lo.rotation_euler = (math.radians(70), 0, 0)
    g.location = V(x, y, z); return g

def lamp(x, y, z, color=0xffd9a0, energy=600):
    g = K.empty("lamp"); base = K.cyl_mesh(2.2, 0.6, K.toy(0x30343c, 0.4), "lbase", 24); base.parent = g; base.location = V(0, 0.3, 0)
    pole = K.cyl_mesh(0.25, 9, K.toy(0x30343c, 0.4), "lpole"); pole.parent = g; pole.location = V(0, 5, 0)
    shade = K.cyl_mesh(3.2, 3.5, K.toy(0xf2e6cf, 0.8, emit=color, emit_k=1.5), "lshade", 28, r2=1.8); shade.parent = g; shade.location = V(0, 10.5, 0)
    li = bpy.data.lights.new("lampl", "POINT"); li.energy = energy; li.color = srgb2lin(hexrgb(color)); lo = bpy.data.objects.new("lampl", li); K.COL.objects.link(lo); lo.parent = g; lo.location = V(0, 9.5, 0)
    g.location = V(x, y, z); return g

def clock(x, y, z, r=3.0, color=0xf4f1ea):
    """Wall/desk clock; set g['hand'] rotation for elapsed time with set_clock()."""
    g = K.empty("clock"); f = K.cyl_mesh(r, 0.6, K.toy(color, 0.4), "cface", 40); f.parent = g; f.rotation_euler = (math.pi / 2, 0, 0)
    rim = K.cyl_mesh(r * 1.08, 0.5, K.toy(0xe25b45, 0.3), "crim", 40); rim.parent = g; rim.rotation_euler = (math.pi / 2, 0, 0); rim.location = (0, 0.1, 0)
    hp = K.empty("hpivot", g); hp.location = (0, -0.4, 0); hd = K.box_mesh(0.25, r * 0.8, 0.12, K.toy(0x222222, 0.3), "chand"); hd.parent = hp; hd.location = (0, 0, r * 0.4)
    g["hand"] = hp.name; g.location = V(x, y, z); return g

def set_clock(g, turns):
    bpy.data.objects[g["hand"]].rotation_euler = (0, -turns * 2 * math.pi, 0)

def paw(color=0x8a8f99, pad=0xf2b8c0, s=1.0):
    """A giant furry cat paw (felt look) for 'toys come alive' scares."""
    g = K.empty("paw"); m = mat_for("felt", color, "paw"); pm = mat_for("felt", pad, "pad")
    b = K.sphere_mesh(1.0, m, "pawbody", 28, 18); b.parent = g; b.scale = (9 * s, 7 * s, 5 * s)
    for i, dx in enumerate((-5, -1.7, 1.7, 5)):
        t = K.sphere_mesh(2.3 * s, m, "toe", 18, 12); t.parent = g; t.location = (dx * s, -6.2 * s, -1.0 * s); t.scale = (1, 1.1, 0.85)
        p = K.sphere_mesh(0.9 * s, pm, "toepad", 12, 8); p.parent = t; p.location = (0, -0.3, -1.9); p.scale = (1, 1, 0.4)
    return g
