"""Vector painting kit for zoom layers (cairo). Every painter bleeds well past the 1080x1920 frame.
Looks: "painted" (soft gradients, wobbly edges, grain + bloom in post), "flat" (clean fills, crisp), "lowpoly" (facets).
Set once per story: kit.LOOK = "painted" | "flat" | "lowpoly".
Colours are 0-255 RGB tuples; alpha 0-1.
"""
import math, random
import cairo

LOOK = "painted"
BL = (-2200, -2600, 3280, 4520)  # bleed rect: far past the frame so parent windows are always filled

def rgb(c, a=1.0): return (c[0] / 255, c[1] / 255, c[2] / 255, a)
def mix(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
def shade(c, k): return tuple(max(0, min(255, v * k)) for v in c)

def fill_all(c, col):
    c.set_source_rgba(*rgb(col)); c.rectangle(*BL[:2], BL[2] - BL[0], BL[3] - BL[1]); c.fill()

def sky(c, top, bottom, y0=-200, y1=1700, steps=None):
    """Vertical gradient over the whole bleed; flat look bands it into 6 steps."""
    if LOOK == "painted":
        g = cairo.LinearGradient(0, y0, 0, y1); g.add_color_stop_rgba(0, *rgb(top)); g.add_color_stop_rgba(1, *rgb(bottom))
        c.set_source(g); c.rectangle(*BL[:2], BL[2] - BL[0], BL[3] - BL[1]); c.fill()
    else:
        n = steps or (6 if LOOK == "flat" else 9); fill_all(c, top)
        for i in range(n):
            t = (i + 1) / n; y = y0 + (y1 - y0) * (i + 0.5) / n
            c.set_source_rgba(*rgb(mix(top, bottom, t))); c.rectangle(BL[0], y, BL[2] - BL[0], BL[3] - y); c.fill()

def glow(c, x, y, r, col, a=0.8):
    g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *rgb(col, a)); g.add_color_stop_rgba(1, *rgb(col, 0))
    c.set_source(g); c.arc(x, y, r, 0, 2 * math.pi); c.fill()

def disc(c, x, y, r, col, a=1.0):
    c.set_source_rgba(*rgb(col, a)); c.new_sub_path(); c.arc(x, y, r, 0, 2 * math.pi); c.fill()

def blob_path(c, cx, cy, rx, ry, seed=0, wob=0.08, n=None):
    """Closed organic shape: smooth wobbly curve (painted/flat) or a facet polygon (lowpoly)."""
    rnd = random.Random(seed); n = n or (9 if LOOK == "lowpoly" else 14)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n; k = 1 + rnd.uniform(-wob, wob)
        pts.append((cx + math.cos(a) * rx * k, cy + math.sin(a) * ry * k))
    c.new_path()
    if LOOK == "lowpoly":
        c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path(); return pts
    mids = [((pts[i][0] + pts[(i + 1) % n][0]) / 2, (pts[i][1] + pts[(i + 1) % n][1]) / 2) for i in range(n)]
    c.move_to(*mids[-1])
    for i in range(n): c.curve_to(*pts[i], *pts[i], *mids[i])
    c.close_path(); return pts

def blob(c, cx, cy, rx, ry, col, seed=0, wob=0.08, light=None):
    """Filled blob. light: (dx, dy) direction of a soft highlight (painted) / lit facets (lowpoly)."""
    pts = blob_path(c, cx, cy, rx, ry, seed, wob)
    if LOOK == "painted" and light:
        g = cairo.RadialGradient(cx + light[0] * rx * 0.5, cy + light[1] * ry * 0.5, 0, cx, cy, max(rx, ry) * 1.1)
        g.add_color_stop_rgba(0, *rgb(shade(col, 1.18))); g.add_color_stop_rgba(1, *rgb(shade(col, 0.82))); c.set_source(g)
    else: c.set_source_rgba(*rgb(col))
    c.fill()
    if LOOK == "lowpoly":  # facet shading: triangles from the centre, brightness by facing direction
        lx, ly = light or (-0.5, -0.8)
        for i in range(len(pts)):
            p, q = pts[i], pts[(i + 1) % len(pts)]; mx, my = (p[0] + q[0]) / 2 - cx, (p[1] + q[1]) / 2 - cy
            d = (mx * lx + my * ly) / (math.hypot(mx, my) * math.hypot(lx, ly) + 1e-6)
            c.set_source_rgba(*rgb(shade(col, 1 + 0.16 * d))); c.move_to(cx, cy); c.line_to(*p); c.line_to(*q); c.close_path(); c.fill()

def cloud(c, x, y, w, col=(250, 246, 255), under=(200, 190, 230), seed=1, drift=0):
    rnd = random.Random(seed); x += drift
    puffs = [(x + rnd.uniform(-0.45, 0.45) * w, y + rnd.uniform(-0.12, 0.08) * w, w * rnd.uniform(0.16, 0.3)) for _ in range(7)]
    for px, py, r in puffs: blob(c, px, py + r * 0.18, r * 1.05, r * 0.9, under, seed=int(px), wob=0.06)
    for px, py, r in puffs: blob(c, px, py, r, r * 0.86, col, seed=int(py), wob=0.06, light=(-0.4, -0.8))

def hills(c, y, amp, col, seed=0, freq=0.004, x0=-2200, x1=3300):
    rnd = random.Random(seed); ph = [rnd.uniform(0, 6.28) for _ in range(3)]; c.new_path(); c.move_to(x0, BL[3])
    step = 160 if LOOK == "lowpoly" else 20
    for x in range(x0, x1 + step, step):
        h = amp * (0.6 * math.sin(x * freq + ph[0]) + 0.3 * math.sin(x * freq * 2.3 + ph[1]) + 0.1 * math.sin(x * freq * 5.1 + ph[2]))
        c.line_to(x, y - h)
    c.line_to(x1, BL[3]); c.close_path(); c.set_source_rgba(*rgb(col)); c.fill()

def waves(c, y0, y1, col, t, a=0.35, gap=46, speed=30, seed=3):
    """Horizontal glints on water between y0 and y1 (perspective: lines get closer toward y0)."""
    rnd = random.Random(seed); c.set_line_cap(cairo.LINE_CAP_ROUND)
    y = y0; k = 0
    while y < y1:
        frac = (y - y0) / max(y1 - y0, 1); g = gap * (0.35 + frac)
        for j in range(16):
            x = (rnd.uniform(-1600, 2700) + (speed * t if k % 2 else -speed * t) * (0.5 + frac)) % 4300 - 1600
            L = rnd.uniform(40, 160) * (0.4 + frac)
            c.set_source_rgba(*rgb(col, a * (0.4 + 0.6 * frac))); c.set_line_width(3 + 5 * frac); c.move_to(x, y); c.line_to(x + L, y); c.stroke()
        y += g; k += 1

def rain(c, t, T, rect, col=(200, 215, 240), a=0.35, n=140, cycles=6, seed=5, slant=0.15):
    """Streaks that loop exactly every T/cycles seconds (seamless loops)."""
    rnd = random.Random(seed); x0, y0, x1, y1 = rect; h = y1 - y0; c.set_line_width(3); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(n):
        x = rnd.uniform(x0, x1); ph = rnd.random(); L = rnd.uniform(40, 110)
        y = y0 + ((ph + t * cycles / T) % 1) * h
        c.set_source_rgba(*rgb(col, a * rnd.uniform(0.5, 1))); c.move_to(x, y); c.line_to(x - L * slant, y - L); c.stroke()

def stars(c, rect, n=160, t=0, seed=9, col=(255, 255, 255)):
    rnd = random.Random(seed); x0, y0, x1, y1 = rect
    for i in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1); tw = 0.5 + 0.5 * math.sin(t * rnd.uniform(1, 3) + i)
        disc(c, x, y, rnd.uniform(1.5, 4), col, 0.3 + 0.6 * tw)

def gloss(c, x, y, rx, ry, a=0.55, ang=-0.6):
    """Curved specular highlight (glass, eyes, drops)."""
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(rx, ry); c.new_path(); c.arc(0, 0, 1, math.pi * 1.1, math.pi * 1.6)
    c.restore(); c.set_source_rgba(1, 1, 1, a); c.set_line_width(max(rx, ry) * 0.12); c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()

def outline(c, w=6, col=(25, 20, 35), a=0.9):
    """Flat look: ink outline of the current path (call after building a path with preserve)."""
    c.set_source_rgba(*rgb(col, a)); c.set_line_width(w); c.stroke()
