"""Infinite zoom engine: nested vector layers, exponential zoom about each window's fixed point.

Each layer is drawn in its own 1080x1920 "layer space" with cairo. A Window inside layer k holds layer k+1:
layer k+1's full frame maps into the window as  x -> (cx, cy) + s * (x - (540, 960)), clipped by the window shape.
Rules (checked by check_story):
  * the window shape must CONTAIN the mapped rect (all four corners), or the switch to the next layer pops;
  * every layer must paint past its own frame (bleed) far enough to fill its parent's window shape.
The camera at progress p (float): base layer k=floor(p), f=p-k, zoom Z=s_k^-f about the fixed point of the window map.
At f=1 the next layer fills the frame exactly, so p can run continuously across layers (and loop if layer n == layer 0).
"""
import math
import cairo
import numpy as np

W, H = 1080, 1920
CX, CY = W / 2, H / 2
HALF_DIAG = math.hypot(CX, CY)

class Window:
    def __init__(self, cx, cy, r=None, shape="circle", s=None, w=None, h=None, corner=0, path=None):
        self.cx, self.cy, self.r, self.shape, self.w, self.h, self.corner, self._path = cx, cy, r, shape, w, h, corner, path
        if s is None:
            if shape == "circle": s = r / HALF_DIAG * 0.985
            elif shape in ("rect", "roundrect"):
                s = min(w / W, h / H) * (0.985 if shape == "rect" else 1.0)
                if shape == "roundrect":  # corners cut the rect: shrink until the corner arcs clear it
                    while s > 0.01 and not self.contains_rect(s): s *= 0.98
            else: raise ValueError("custom shapes need an explicit s")
        self.s = s
    def path(self, c):
        c.new_path()
        if self._path: self._path(c); return
        if self.shape == "circle": c.arc(self.cx, self.cy, self.r, 0, 2 * math.pi)
        elif self.shape == "rect": c.rectangle(self.cx - self.w / 2, self.cy - self.h / 2, self.w, self.h)
        else:
            x0, y0, w, h, k = self.cx - self.w / 2, self.cy - self.h / 2, self.w, self.h, self.corner
            c.new_sub_path(); c.arc(x0 + w - k, y0 + k, k, -math.pi / 2, 0); c.arc(x0 + w - k, y0 + h - k, k, 0, math.pi / 2)
            c.arc(x0 + k, y0 + h - k, k, math.pi / 2, math.pi); c.arc(x0 + k, y0 + k, k, math.pi, 1.5 * math.pi); c.close_path()
    def matrix(self, s=None):
        s = s or self.s; return cairo.Matrix(s, 0, 0, s, self.cx - s * CX, self.cy - s * CY)
    def fixed_point(self):
        s = self.s; return ((self.cx - s * CX) / (1 - s), (self.cy - s * CY) / (1 - s))
    def corners(self, s=None):
        s = s or self.s; return [(self.cx + s * (x - CX), self.cy + s * (y - CY)) for x, y in ((0, 0), (W, 0), (0, H), (W, H))]
    def contains_rect(self, s=None):
        surf = cairo.ImageSurface(cairo.FORMAT_A8, 4, 4); c = cairo.Context(surf); self.path(c)
        return all(c.in_fill(x, y) for x, y in self.corners(s))
    def bbox(self):
        surf = cairo.ImageSurface(cairo.FORMAT_A8, 4, 4); c = cairo.Context(surf); self.path(c); return c.fill_extents()

class Layer:
    """draw(c, t): paint the layer (bleed past the frame!). over(c, t): optional, painted on top of the window
    (frames, glints, rain on the glass). window: Window holding the next layer, or None for a final layer.
    focus: optional list of (x0,y0,x1,y1) boxes in layer space that captions must not cover."""
    def __init__(self, name, draw, window=None, over=None, focus=None):
        self.name, self.draw, self.window, self.over, self.focus = name, draw, window, over, focus or []

class Story:
    def __init__(self, layers, line_layers, loop=False, look="painted", accent=(255, 214, 0)):
        """line_layers: layer index for each narration line, e.g. [0,1,2,2,3,4]. Zoom-in when it rises, zoom-out
        when it falls. With loop=True the last layer's window must hold layer 0 again (zoom in) or layer 0's
        parent is the last layer (zoom out); the video then ends on exactly its first frame."""
        self.layers, self.line_layers, self.loop, self.look, self.accent = layers, line_layers, loop, look, accent
        self.n = len(layers)

    def layer(self, k):
        if self.loop: return self.layers[k % self.n]
        return self.layers[k] if 0 <= k < self.n else None

    # ------------------------------------------------------------ camera timeline
    def keys(self, lines, T):
        """(time, p) keyframes: arrive at each new layer just after its first line starts."""
        ks = [(0.0, float(self.line_layers[0]))]
        for i in range(1, len(lines)):
            if self.line_layers[i] != self.line_layers[i - 1]:
                ks.append((lines[i]["start"] + 0.25, float(self.line_layers[i])))
        if self.loop:
            last = self.line_layers[-1]; step = 1 if (len(self.line_layers) < 2 or self.line_layers[-1] >= self.line_layers[0]) else -1
            ks.append((T, float(last + step)))
        return ks

    def p_at(self, t, lines, T):
        ks = self.keys(lines, T)
        if t <= ks[0][0]: return ks[0][1]
        for j in range(len(ks) - 1):
            (t0, p0), (t1, p1) = ks[j], ks[j + 1]
            if t0 <= t <= t1: return self._seg(t, t0, p0, t1, p1, self._v(ks, j), self._v(ks, j + 1))
        t0, p0 = ks[-1]; d = 1 if self.line_layers[-1] >= self.line_layers[0] else -1
        return p0 + d * 0.25 * min(1, (t - t0) / max(T - t0, 0.5))  # final drift on a non-looping ending

    def _v(self, ks, j):
        """drift speed (layers/s) used at keyframe j, so speed is continuous across keyframes."""
        if j >= len(ks) - 1: j = 0 if self.loop else len(ks) - 2
        (t0, p0), (t1, p1) = ks[j], ks[j + 1]; return 0.3 * (p1 - p0) / max(t1 - t0, 0.5)

    def _seg(self, t, t0, p0, t1, p1, v0, v1):
        seg = t1 - t0; D = min(1.7, 0.5 * seg); tm = t1 - D; dp = p1 - p0
        pm = p0 + v0 * (tm - t0)  # slow drift while the line is read
        if t <= tm: return p0 + v0 * (t - t0)
        u = (t - tm) / D; m0, m1 = v0 * D, v1 * D  # Hermite dive with matched speeds at both ends
        h00, h10, h01, h11 = 2 * u**3 - 3 * u**2 + 1, u**3 - 2 * u**2 + u, -2 * u**3 + 3 * u**2, u**3 - u**2
        return h00 * pm + h10 * m0 + h01 * p1 + h11 * m1

    def base_matrix(self, p):
        k = math.floor(p); f = p - k; L = self.layer(k)
        if L is None or L.window is None or f == 0: return k, cairo.Matrix()
        s = L.window.s; Z = s ** (-f); fx, fy = L.window.fixed_point()
        return k, cairo.Matrix(Z, 0, 0, Z, fx * (1 - Z), fy * (1 - Z))

    # ------------------------------------------------------------ drawing
    def render(self, p, t, scale=1.0):
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, int(W * scale), int(H * scale)); c = cairo.Context(surf)
        c.scale(scale, scale); k, M = self.base_matrix(p); c.transform(M)
        self._chain(c, k, t, 0, M.xx * scale)
        surf.flush(); a = np.ndarray((surf.get_height(), surf.get_stride() // 4, 4), np.uint8, surf.get_data())
        return a[:, :surf.get_width(), 2::-1].copy()  # BGRA -> RGB

    def _chain(self, c, k, t, depth, zoom):
        L = self.layer(k)
        if L is None: return
        c.save(); L.draw(c, t)
        win = L.window
        if win is not None and depth < 5 and self.layer(k + 1) is not None:
            x0, y0, x1, y1 = win.bbox()
            if (x1 - x0) * zoom > 3:
                c.save(); win.path(c); c.clip(); c.transform(win.matrix())
                self._chain(c, k + 1, t, depth + 1, zoom * win.s); c.restore()
        if L.over: L.over(c, t)
        c.restore()

    def subjects(self, p):
        """screen boxes to keep captions off: the current window and any focus boxes; plus ring (cx,cy,r) if round."""
        k, M = self.base_matrix(p); L = self.layer(k); out = []; ring = None
        if L is None: return out, ring
        def tb(b):
            xs, ys = zip(*[M.transform_point(x, y) for x, y in ((b[0], b[1]), (b[2], b[1]), (b[0], b[3]), (b[2], b[3]))])
            return (min(xs), min(ys), max(xs), max(ys))
        for b in L.focus: out.append(tb(b))
        if L.window is not None:
            bb = tb(L.window.bbox())
            if (bb[2] - bb[0]) < W * 0.9: out.append(bb)  # a window that fills the screen is the scene, not a subject
            if L.window.shape == "circle":
                cx, cy = M.transform_point(L.window.cx, L.window.cy); ring = (cx, cy, L.window.r * M.xx)
        return out, ring

def check_story(story):
    """Window sanity: each window must contain its mapped rect. Returns a list of problems."""
    probs = []
    for i, L in enumerate(story.layers):
        if L.window is not None and not L.window.contains_rect():
            probs.append(f"layer {i} '{L.name}': window shape does not contain the next layer's frame; lower s or enlarge the shape")
        if L.window is not None and not (0.02 < L.window.s < 0.6):
            probs.append(f"layer {i} '{L.name}': window scale {L.window.s:.3f} is outside 0.02-0.6 (too fast or too slow a zoom)")
    if story.loop and story.layers[-1].window is None:
        probs.append("loop=True but the last layer has no window to hold layer 0")
    return probs
