"""Example story (Blender route): "How a pencil is made" - toy pencil factory on a wooden desk, one shot per line.
Copy the STRUCTURE (constants, build() returning update + shots with area/update/camera/subjects); invent new sets.
Coordinates are three-style (x right, y up, z toward viewer) through V(); 1 unit = 1 cm.
script.txt:
  Every pencil starts as two powders: *graphite* and clay.
  Mixed with water, the paste is squeezed into thin *rods*, then baked at about a thousand degrees.
  Meanwhile, a block of *cedar* is sliced into slats, and each slat gets eight grooves.
  A rod drops into every groove, and a second slat is glued on top, like a *sandwich*.
  The sandwich is cut into eight pencils, and each one gets a coat of *paint*.
  About fourteen billion are made every year. This one is *yours*.
"""
import math, random
import bpy
from minikit import *  # noqa: F401,F403  (V, ease, lerp, props...)
import minikit as K

STAGE = dict(bg=0xf4e7d3, table=0xb98352)
CAPTION_STYLE = "sticker"
ACCENT = (255, 92, 56)
MUSIC = "playful toy-box pop, plucky marimba, glockenspiel, light claps, bouncy 110 bpm, cheerful, no vocals"

def build(lines, T):
    crew, tick = [], []
    def add_worker(seed, x, z, ry, mode):
        w = K.worker(seed); w.location = V(x, 0, z); w.rotation_euler.z = ry; w["baseZ"] = 0.0; crew.append((w, mode)); return w
    def scenery(cx, seed):
        r = random.Random(seed)
        for i in range(7):
            t = K.tree(seed + i, 0.8 + r.random() * 0.6); t.location = V(cx - 30 + r.random() * 60, 0, -14 - r.random() * 12)

    # ---- shot 1: two powder mounds and a shovel crew
    A = 0
    graphite = K.mound(0x3b3e45, 6, 3.4, 1, rough=0.5, metal=0.35); graphite.location = V(A - 5, 0, 0)
    clay = K.mound(0xd9c29b, 5.5, 3, 2); clay.location = V(A + 6.5, 0, 1)
    K.building(9, 6, 7, 0xe8e2d6, 0x3e6fb0).location = V(A + 2, 0, -14)
    for i, (x, z, ry) in enumerate([(-11, 4, 0.8), (-1, 6, -0.4), (1.5, 5.5, 0.5), (12, 4.5, -0.9), (4, 8, 0.1)]): add_worker(10 + i, A + x, z, ry, "work")
    scenery(A, 3)

    # ---- shot 2: mixer drum -> extruder squeezing a rod -> kiln
    B = 80
    drum = K.cyl_mesh(2.3, 5, K.toy(0x8d99a8), "drum", 24, axis="x"); drum.location = V(B - 9, 4.2, 0)
    for i in range(4):
        s = K.box_mesh(5.2, 0.25, 0.4, K.toy(0xd9534f), "stripe"); s.parent = drum; a = i * math.pi / 2; s.location = (0, 2.25 * math.cos(a), 2.25 * math.sin(a)); s.rotation_euler = (a, 0, 0)
    K.box(5, 2, 4, 0x5b6573).location = V(B - 9, 0, 0)
    ext = K.box(4, 3, 3, 0xf0b429); ext.location = V(B - 2, 0, 0)
    rod = K.cyl_mesh(0.28, 1, K.toy(0x1f2024, 0.35), "rod", 16, axis="x"); rod.location = V(B + 0.5, 1.6, 0)
    K.box(8, 0.5, 4, 0x6d4c35).location = V(B + 6, 0, 4.5)
    for i in range(9): K.cyl_mesh(0.2, 7, K.toy(0x1f2024, 0.35), "baked", 12, axis="x").location = V(B + 6, 0.72, 3 + i * 0.36)
    kl = K.kiln(); kl.location = V(B + 13, 0, -1); door = bpy.data.objects[kl["door"]]
    sm = K.smoke(7, 4); sm.location = V(B + 15.5, 10.5, -2.5); tick.append(lambda t: K.tick_smoke(sm, t))
    for i, (x, z, ry, m) in enumerate([(-14, 4, 0.6, "work"), (0, 7, -0.3, "walk"), (11, 8.5, 0.2, "work")]): add_worker(20 + i, B + x, z, ry, m)
    scenery(B, 5)

    # ---- shot 3: a cedar block, slats, and a grooving machine on a conveyor
    C = 160
    cedar = K.box_mesh(10, 5, 6, K.wood(0xd08a52, 5, "cedarblock"), "cedar", 0.1); cedar.location = V(C - 14, 2.5, -2)
    for i in range(6): s = K.slat(10, 4, 0.5, 0); s.location = V(C - 14, i * 0.52, 4.5); s.rotation_euler.z = 0.05 * i
    belt = K.conveyor(26, 4.4); belt.location = V(C + 4, 0, 0); tick.append(lambda t: K.tick_conveyor(belt, t, 2))
    house = K.box(5, 4.6, 6, 0x2f7d6b); house.location = V(C + 4, 0, 0)
    blade = K.cyl_mesh(1.8, 0.15, K.toy(0xd8dde3, 0.2, metal=0.9), "blade", 32); blade.location = V(C + 4, 5.4, 0); blade.rotation_euler = (math.pi / 2, 0, 0)
    plain = K.slat(9, 4, 0.5, 0); grooved = K.slat(9, 4, 0.5, 8)
    for i, (x, z, ry, m) in enumerate([(-8, 6, 0.7, "walk"), (11, 5, -0.6, "work")]): add_worker(30 + i, C + x, z, ry, m)
    scenery(C, 7)

    # ---- shot 4: rods drop into the grooves, the top slat closes the sandwich
    D = 240
    bottom = K.slat(12, 4, 0.5, 8); bottom.location = V(D, 0, 0)
    rods = [K.cyl_mesh(0.17, 12, K.toy(0x1f2024, 0.35), "core", 12, axis="x") for _ in range(8)]
    top = K.slat(12, 4, 0.5, 8); top.rotation_euler = (math.pi, 0, 0)
    K.cyl_mesh(0.35, 1.6, K.toy(0xfafafa)).location = V(D - 7.5, 1.6, 3)
    for i, (x, z, ry, m) in enumerate([(-8, 3, 0.9, "work"), (7.5, 4, -0.8, "idle"), (3, 6, 0.1, "idle")]): add_worker(40 + i, D + x, z, ry, m)
    scenery(D, 9)

    # ---- shot 5: the sandwich is cut into 8 sticks that pass through a paint arch
    E = 320
    K.box(4, 4, 8, 0x7a52d1).location = V(E - 8, 0, 0)
    for z in (-5, 5): K.box(0.8, 6, 0.8, 0x2f6fde).location = V(E + 3, 0, z)
    K.box(0.8, 0.8, 10.8, 0x2f6fde).location = V(E + 3, 6, 0)
    mist = K.smoke(5, 9, color=0xffe066); mist.location = V(E + 3, 0.5, 0); mist.scale = (0.5, 0.5, 0.35); tick.append(lambda t: K.tick_smoke(mist, t * 2))
    sticks = [K.pencil(9, 0.45, 0xd9a066, eraser=False) for _ in range(8)]
    for i, (x, z, ry, m) in enumerate([(-6, 7, 0.5, "idle"), (12, 6, -0.7, "work")]): add_worker(50 + i, E + x, z, ry, m)
    scenery(E, 11)

    # ---- shot 6: a real-size pencil lies across the toy town; a giant hand picks it up
    F = 420
    big = K.pencil(56, 3.1, 0xf5c400); big.location = V(F, 3.1, 2); big.rotation_euler.z = 0.55
    for i, (x, z, c) in enumerate([(-26, -12, 0xe8e2d6), (-12, -16, 0xf2d0a4), (10, -15, 0xd6e4f0), (26, -11, 0xf0c8c8)]):
        K.building(7, 5 + i, 6, c, [0x3e6fb0, 0x8a3b2e, 0x2f7d6b, 0x7a52d1][i]).location = V(F + x, 0, z)
    for i in range(9): add_worker(60 + i, F - 16 + i * 4, 12 + (i % 2) * 2.5, math.pi + (i - 4) * 0.08, "cheer")
    hnd = K.hand(); hnd.rotation_euler.z = math.pi / 2 + 0.55; hnd.scale = (2.0, 2.0, 2.0)
    scenery(F, 13)

    s1 = [-1.75 + i * 0.5 for i in range(8)]
    def update(t):
        for f in tick: f(t)
        for w, m in crew: K.anim_worker(w, t, walk=m == "walk", work=m == "work", cheer=m == "cheer")
        drum.rotation_euler.x = t * 1.6; blade.rotation_euler.z = t * 12
    def u2(t, u):  # shot 2
        L = 0.5 + ease_out(u * 1.3) * 11; rod.scale = (L, 1, 1); rod.location = V(B + L / 2, 1.6, 0)
        door.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 5 + 2 * math.sin(t * 5)
    def u3(t, u):
        plain.location = V(C - 6 + 9.5 * min(1, u * 1.6), 1.22, 0); grooved.location = V(C + 4 + max(0, u * 1.6 - 0.6) * 9, 1.22, 0)
        for o in [grooved] + list(grooved.children): o.hide_render = u <= 0.38
    def u4(t, u):
        for i, r in enumerate(rods):
            a = 0.04 + i * 0.055; k = ease_out((u - a) / 0.1); r.location = V(D, lerp(7, 0.5, k), s1[i]); r.hide_render = u < a - 0.02
        k = ease((u - 0.6) / 0.25); top.location = V(D, lerp(9, 1.0, k), 0)
    def u5(t, u):
        for i, p in enumerate(sticks):
            x = E - 5 + u * 20 - i * 0.12; spread = min(1, max(0, (x - (E - 6)) / 6))
            p.location = V(x, 0.45, (i - 3.5) * (0.95 + spread * 0.5)); p.rotation_euler.x = math.pi / 6
            paint = min(1, max(0, (x - (E + 2)) / 2.5)); a, b = K.hexrgb(0xd9a066), K.hexrgb(0xf5c400)
            K.set_color(bpy.data.objects[p["body"]].data.materials[0], tuple(a[j] + (b[j] - a[j]) * paint for j in range(3)))
    def u6(t, u):
        d, g, lift = ease((u - 0.5) / 0.28), ease((u - 0.78) / 0.12), ease((u - 0.88) / 0.12)
        hnd.location = V(F + 2, lerp(80, 11.5, d) + lift * 3, 2.3); K.curl(hnd, g); big.location = V(F, 3.1 + lift * 3, 2)
        for o in [hnd] + list(hnd.children_recursive): o.hide_render = u <= 0.45
    O = K.orbit
    cam = lambda tgt, dist, elev, azim, **k: dict(pos=O(tgt, dist, elev, azim), look=V(*tgt), **k)
    shots = [
        dict(line=0, area=A, subjects=lambda t, u: [graphite, clay],
             camera=lambda t, u: cam((A + 0.5, 1.5, 1), lerp(62, 44, ease(u)), lerp(50, 38, ease(u)), lerp(-8, 6, ease(u)), fstop=1.6)),
        dict(line=1, area=B, update=u2, subjects=lambda t, u: [ext, rod, kl],
             camera=lambda t, u: cam((B + 2 + 4 * ease(u), 2.5, 0.5), 58, 36, lerp(-28, -6, ease(u)), fstop=1.8)),
        dict(line=2, area=C, update=u3, subjects=lambda t, u: [house, plain, grooved],
             camera=lambda t, u: cam((C + 1, 1.5, 0), lerp(56, 42, ease(u)), 40, lerp(12, 0, ease(u)), fstop=1.6)),
        dict(line=3, area=D, update=u4, subjects=lambda t, u: [bottom, top],
             camera=lambda t, u: cam((D, 0.6, 0), lerp(36, 27, ease(u)), lerp(66, 46, ease(u)), lerp(20, 34, ease(u)), fstop=1.4)),
        dict(line=4, area=E, update=u5, subjects=lambda t, u: sticks,
             camera=lambda t, u: cam((E + 3, 0.8, 0), 40, 36, lerp(-40, 18, ease(u)), fstop=1.6)),
        dict(line=5, area=F, update=u6, subjects=lambda t, u: [big, hnd] if u > 0.5 else [big],
             camera=lambda t, u: cam((F, lerp(3, 7, ease(u)), 0), lerp(58, 105, ease(u)), lerp(28, 42, ease(u)), lerp(4, -6, ease(u)), fstop=2.4)),
    ]
    return update, shots
