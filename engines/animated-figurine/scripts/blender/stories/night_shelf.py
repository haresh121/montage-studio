"""Example (figurine skill): "Night shelf" - toys come alive, funny skit; two vinyl figurines on a shelf at night.
Copy the STRUCTURE; invent new casts/sets every time. Recurring cast: keep CAST in ~/.shortvoice/cast/<series>.json.
script.txt:
  Every night, when the lights go out, the *shelf* wakes up.
  MIA: Bo! Did you *hear* that?
  BO: Relax. It was just the *cat*.
  It was not just the *cat*.
  MIA: *Run*!
  By morning, they were back in place, perfectly *still*.
  BO: Same time *tomorrow*?
"""
import math
import bpy
import minikit as K, figkit as F
from minikit import V, ease, lerp

LOOK = "vinyl"             # vinyl | clay | felt | porcelain  (clay/felt -> STEP = 12)
STEP = 0
STAGE = dict(bg=0x1c2036, table=None)
CAPTION_STYLE = "wipe"
ACCENT = (255, 205, 80)
MUSIC = "playful mysterious pizzicato strings, celesta, soft tiptoe percussion, 95 bpm, sneaky and cute, no vocals"
CAST = {"MIA": dict(look=LOOK, body="chibi", accessory="hair", colors=dict(body=0xe86f8c, shoe=0x3b3b58)),
        "BO": dict(look=LOOK, body="chibi", accessory="cap", colors=dict(body=0x5fa7d9, shoe=0xf2a03d))}

def build(lines, T, talk):
    F.shelf(0x7a4d33, 90, 12, back=False); F.books(-17, 0, -2, 6, 3); F.books(9, 0, -2, 6, 8)
    wall = K.box_mesh(200, 120, 1, K.toy(0x2e3352, 0.9, coat=0), "wall"); wall.location = V(0, 20, -31)
    F.lamp(-26, 0, 2, energy=900)
    F.night_window(0, 6, -30, 30, 36)
    sun = bpy.data.objects["sun"]; sun.data.energy = 1.3; sun.data.color = (0.6, 0.7, 1.0)  # night: cool moon + warm lamp
    mia = F.figure("MIA", seed=1, **CAST["MIA"]); bo = F.figure("BO", seed=2, **CAST["BO"])
    F.place_fig(mia, -4, 0, 0, 0); F.place_fig(bo, 4, 0, 0, 0)
    pw = F.paw(); pw.location = V(60, 6, 0); pw.rotation_euler = (0, 0, math.radians(90))
    cast = {"MIA": mia, "BO": bo}
    day = [False]
    def update(t):
        for n, r in cast.items(): F.face(r, t, talk(n, t), blink_seed=hash(n) % 7, mood="happy")
    def s1(t, u):  # frozen toys, then they wake: blink on, stretch
        for r in (mia, bo): F.pose(r, F.mixpose("stand", "cheer", max(0, u - 0.5) * 2), t, idle=u > 0.4)
    def s2(t, u):
        if u > 0: F.place_fig(mia, -4, 0, 0, lerp(0, 50, ease(u * 3))); F.pose(mia, "talk", t)
    def s3(t, u):
        if u > 0: F.place_fig(bo, 4, 0, 0, -40); F.pose(bo, "shrug", t)
    def s4(t, u):  # the paw slides in
        if u > 0: pw.location = V(lerp(60, 22, ease(u)), 6 + 2 * math.sin(t * 3), 1)
    def s5(t, u):  # both run along the shelf
        if u > 0:
            F.place_fig(mia, lerp(-4, -30, ease(u)), 0, 0, -90); F.place_fig(bo, lerp(4, -22, ease(u)), 0, 0, -90)
            for r in (mia, bo): F.pose(r, F.addpose(F.POSES["run"], F.walkpose(t, 1.8, 0.8)), t); F.walk_bob(r, t, 1.8)
            pw.location = V(lerp(22, 8, ease(u)), 6, 1)
    def s6(t, u):  # morning: back in place, stiff
        if u > 0:
            pw.location = V(80, 6, 1); sun.data.energy = 4.0; sun.data.color = (1, 0.95, 0.85)
            F.place_fig(mia, -4, 0, 0, 0); F.place_fig(bo, 4, 0, 0, 0)
            for r in (mia, bo): F.pose(r, "stand", t, idle=False)
    def s7(t, u):
        if u > 0: F.place_fig(bo, 4, 0, 0, -12); F.pose(bo, "wave", t)
    O = K.orbit
    cam = lambda tg, d, e, az, **k: dict(pos=O(tg, d, e, az), look=V(*tg), **k)
    shots = [dict(line=0, update=s1, camera=lambda t, u: cam((0, 4, 0), lerp(60, 40, ease(u)), 8, 0, fstop=2.0), subjects=lambda t, u: [mia, bo]),
             dict(line=1, update=s2, camera=lambda t, u: cam((-2, 4, 0), 26, 6, 18, fstop=1.6), subjects=lambda t, u: [mia, bo]),
             dict(line=2, update=s3, camera=lambda t, u: cam((3, 4, 0), 24, 6, -16, fstop=1.6), subjects=lambda t, u: [bo, mia]),
             dict(line=3, update=s4, camera=lambda t, u: cam((10, 5, 0), 48, 10, 10, fstop=2.2), subjects=lambda t, u: [mia, bo, pw]),
             dict(line=4, update=s5, camera=lambda t, u: cam((lerp(-2, -24, ease(u)), 4, 0), 44, 12, -20, fstop=2.0), subjects=lambda t, u: [mia, bo]),
             dict(line=5, update=s6, camera=lambda t, u: cam((0, 4, 0), lerp(34, 44, ease(u)), 8, 0, fstop=2.0), subjects=lambda t, u: [mia, bo]),
             dict(line=6, update=s7, camera=lambda t, u: cam((4, 4.5, 0), 20, 5, -8, fstop=1.6), subjects=lambda t, u: [bo])]
    return update, shots, cast
