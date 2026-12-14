"""Example (stickman skill): "The two-minute trick" - mindset lesson, glossy toy stickman in a studio cyc.
Copy the STRUCTURE (constants, build -> update, shots, cast); invent new sets and stories every time.
script.txt (rows starting NAME: are character lines -> speech bubbles; others are narration):
  This is Sam. Sam has one *huge* task, and he keeps avoiding it.
  Every time he looks at it, it feels *heavier*.
  SAM: I'll start tomorrow.
  So here's a trick: promise yourself just *two* minutes. Nothing more.
  Two minutes is too small to fear, so you actually *begin*.
  And once you've begun, the rest feels far more *possible*.
  SAM: Okay. Maybe ten more minutes.
"""
import math
import bpy
import minikit as K, figkit as F
from minikit import V, ease, lerp

LOOK = "glossy"            # glossy | wood | flat | clay  (clay -> STEP = 12)
STEP = 0
STAGE = dict(bg=0xece7df, table=None)
CAPTION_STYLE = "punch"
ACCENT = (255, 196, 0)
MUSIC = "light lo-fi beat, soft electric piano, warm bass, gentle 85 bpm, thoughtful and hopeful, no vocals"

def build(lines, T, talk):
    F.cyc(0xece7df)
    sam = F.figure("SAM", LOOK, "stick", seed=3); F.place_fig(sam, -4, 0, 2, 20)
    task = K.box(8, 8, 8, 0x8c93a3, 0.6, 0.4); task.location = V(5, 0, -2)
    seat = K.box(4, 3, 4, 0xe0a458, 0.5, 0.3); seat.location = V(-18, 0, 4)
    clk = F.clock(10, 15, -8, 2.8)
    bits = []
    for i in range(8):
        b = K.box(3.2, 3.2, 3.2, 0x8c93a3, 0.6, 0.2); b.location = V(5 + (i % 4 - 1.5) * 3.4, 0, -2 + (i // 4) * 3.4); b.hide_render = True; bits.append(b)
    cast = {"SAM": sam}
    def update(t):
        F.face(sam, t, talk("SAM", t))
    def s1(t, u):  # Sam looks at the task, shrugs and turns away
        F.place_fig(sam, -4 - 3 * ease(u), 0, 2, lerp(20, -40, ease(u))); F.pose(sam, F.mixpose("stand", "shrug", u * 2), t)
    def s2(t, u):  # the task grows
        k = 1 + 0.6 * ease(u); task.scale = (k, k, k); F.pose(sam, "sad", t) if u > 0 else None
    def s3(t, u):  # Sam sits on a seat, waves it off
        if u > 0: F.place_fig(sam, -18, 3, 4, 10); F.pose(sam, F.addpose(F.POSES["sit"], F.POSES["talk"]), t)
    def s4(t, u):  # the clock: two minutes
        F.set_clock(clk, 2 / 60 * ease(u) * 6)
        for o in [clk] + list(clk.children_recursive): o.hide_render = u <= 0
        if u > 0: F.place_fig(sam, lerp(-14, -6, ease(u)), 0, 2, 30); F.pose(sam, F.addpose(F.walkpose(t), {}) if u < 0.7 else "think", t)
    def s5(t, u):  # Sam pushes the block
        if u > 0:
            F.place_fig(sam, lerp(-3.5, -1, ease(u)), 0, -2, 90); F.pose(sam, F.addpose(F.POSES["hug"], F.walkpose(t, 0.6, 0.6)), t)
            task.location = V(5 + 3 * ease(u), 0, -2)
    def s6(t, u):  # the block breaks into small, easy pieces; Sam cheers
        if u > 0:
            task.hide_render = True
            for i, b in enumerate(bits): b.hide_render = False; b.location = V(7 + (i % 4 - 1.5) * 3.6 * (1 + ease(u)), 0, -2 + (i // 4) * 3.6 * (1 + ease(u)))
            F.place_fig(sam, 0, 0, 2, 10); F.pose(sam, "cheer", t)
    def s7(t, u):
        if u > 0: F.place_fig(sam, 2, 0, 4, -15); F.pose(sam, "talk", t)
    O = K.orbit
    cam = lambda tg, d, e, az, **k: dict(pos=O(tg, d, e, az), look=V(*tg), **k)
    shots = [dict(line=0, update=s1, camera=lambda t, u: cam((0, 6, 0), lerp(62, 52, ease(u)), 18, lerp(-10, 4, ease(u))), subjects=lambda t, u: [sam, task]),
             dict(line=1, update=s2, camera=lambda t, u: cam((1, 7, 0), 58, lerp(28, 14, ease(u)), 12), subjects=lambda t, u: [sam, task]),
             dict(line=2, update=s3, camera=lambda t, u: cam((-18, 6, 4), 34, 14, 8), subjects=lambda t, u: [sam]),
             dict(line=3, update=s4, camera=lambda t, u: cam((1, 9, -3), 66, 14, lerp(-4, 4, ease(u))), subjects=lambda t, u: [sam, clk]),
             dict(line=4, update=s5, camera=lambda t, u: cam((2, 5, -2), 48, 18, lerp(-35, -20, ease(u))), subjects=lambda t, u: [sam, task]),
             dict(line=5, update=s6, camera=lambda t, u: cam((4, 5, 0), lerp(50, 60, ease(u)), 26, -10), subjects=lambda t, u: [sam] + bits),
             dict(line=6, update=s7, camera=lambda t, u: cam((2, 7, 4), lerp(38, 30, ease(u)), 12, 0), subjects=lambda t, u: [sam])]
    return update, shots, cast
