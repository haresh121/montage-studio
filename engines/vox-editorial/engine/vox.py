#!/usr/bin/env python3
"""Vox-style editorial engine for yt-viral-shorts (1080x1920, 30 fps).

  vox.py PROJ --check            timeline + lint (word hits, dead air > 3 s, safe area, subtitle clash)
  vox.py PROJ --frames           style frames: one still per shot -> PROJ/styleframes.jpg  (works before the voiceover)
  vox.py PROJ --still T          one frame at T seconds -> PROJ/still.png
  vox.py PROJ --thumb "TEXT" [--thumb-t T]   -> PROJ/thumbnail.jpg
  vox.py PROJ --cues             SFX cues for every entrance / draw / transition -> PROJ/audio/cues.json
  vox.py PROJ                    full render -> PROJ/clean.mp4 (+ final.mp4 when PROJ/audio/mix.wav exists)

PROJ holds story.json, assets/ (images from research/images.py) and audio/ (voice.wav, lines.json, words.json, mix.wav).
The five Vox rules are built in: every noun gets a visual on its word, layered (never flat) backgrounds,
constant motion (camera always drifting, items float), seamless transitions (slide / zoom-through / match / whip),
and paper-world craft (prints, cut-outs, tape, highlighter, marker, string).
"""
import argparse, json, math, os, re, subprocess, sys, hashlib
from functools import lru_cache
from pathlib import Path
import numpy as np, cv2, cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
C = np.array([W / 2, H / 2])
SAFE = (65, 288, 950, 1498)          # x0, y0, x1, y1 where nothing important may sit (Shorts UI)
SUB_Y = 1390                         # subtitle box centre (inside safe area, low-centre like Vox)
FONTS = Path(__file__).resolve().parents[1] / "fonts"
ROLE = {"serif": ("PlayfairDisplay.ttf", 800), "serif-light": ("PlayfairDisplay.ttf", 500), "serif-italic": ("PlayfairDisplay-Italic.ttf", 700),
        "typewriter": ("SpecialElite-Regular.ttf", None), "marker": ("PermanentMarker-Regular.ttf", None), "sans": ("Inter.ttf", 650),
        "sans-black": ("Inter.ttf", 850), "condensed": ("Anton-Regular.ttf", None), "caslon": ("LibreCaslon.ttf", 500), "mono": ("SpaceMono-Bold.ttf", None)}

LOOKS = {  # paper, ink, text-on-board, default photo treatment, default frame
    "dark": dict(text=(240, 238, 232), ink=(240, 238, 232), treat="bw", frame="glow", shadow=0.55),
    "desk": dict(text=(28, 28, 30), ink=(24, 24, 26), treat="bw", frame="print", shadow=0.42),
    "board": dict(text=(25, 22, 20), ink=(20, 18, 16), treat="bw", frame="polaroid", shadow=0.5),
    "engraving": dict(text=(22, 20, 18), ink=(22, 20, 18), treat="halftone", frame="cut", shadow=0.25),
}


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ease(u):  # ease in-out cubic
    u = min(1, max(0, u))
    return 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2


def out_back(u, k=1.7):
    u = min(1, max(0, u)) - 1
    return 1 + (k + 1) * u ** 3 + k * u ** 2


def out_cubic(u):
    u = min(1, max(0, u))
    return 1 - (1 - u) ** 3


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


@lru_cache(None)
def font(role, size):
    f, wt = ROLE.get(role, (role, None))
    F = ImageFont.truetype(str(FONTS / f), int(size))
    if wt:
        try:
            axes = F.get_variation_axes()
            F.set_variation_by_axes([wt if b"eight" in a["name"] else min(max(32, a["minimum"]), a["maximum"]) for a in axes])
        except Exception:
            pass
    return F


_KEEP = []


def surf(im):
    """PIL RGBA -> cairo ImageSurface (premultiplied BGRA). Keeps the buffer alive on the surface."""
    a = np.ascontiguousarray(np.array(im.convert("RGBA")))
    al = a[..., 3:4].astype(np.uint16)
    bgra = np.empty_like(a)
    bgra[..., 0] = (a[..., 2] * al[..., 0] // 255)
    bgra[..., 1] = (a[..., 1] * al[..., 0] // 255)
    bgra[..., 2] = (a[..., 0] * al[..., 0] // 255)
    bgra[..., 3] = a[..., 3]
    s = cairo.ImageSurface.create_for_data(memoryview(bgra), cairo.FORMAT_ARGB32, im.width, im.height, im.width * 4)
    _KEEP.append(bgra)  # cairo does not own the buffer; keep it alive
    return s


# ======================================================================= textures (procedural, cached)
def noise(h, w, scale, seed):
    r = np.random.default_rng(seed)
    small = r.random((max(2, h // scale), max(2, w // scale))).astype(np.float32)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC)


def paper_texture(h, w, base, seed=1, fiber=10):
    n = noise(h, w, 90, seed) * 0.5 + noise(h, w, 9, seed + 1) * 0.35 + noise(h, w, 2, seed + 2) * 0.15
    img = np.clip(np.array(base, np.float32)[None, None, :] + (n[..., None] - 0.5) * fiber * 2.2, 0, 255)
    return img.astype(np.uint8)


def cork(h, w, seed=3):
    img = paper_texture(h, w, (150, 106, 66), seed, 16).astype(np.int16)
    r = np.random.default_rng(seed)
    for k, (cnt, rad, dv) in enumerate([(9000, 2, -46), (6000, 1, 34), (2500, 3, -30)]):
        ys, xs = r.integers(0, h, cnt), r.integers(0, w, cnt)
        m = np.zeros((h, w), np.uint8)
        for y, x in zip(ys, xs):
            cv2.circle(m, (int(x), int(y)), rad, 255, -1, cv2.LINE_AA)
        img += (m[..., None].astype(np.int16) * dv // 255)
    return np.clip(img, 0, 255).astype(np.uint8)


def engraving_paper(h, w, seed=5):
    img = paper_texture(h, w, (236, 229, 212), seed, 6).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    shade = noise(h, w, 260, seed + 9)  # where the engraving is darker
    lines = (np.sin((xx + yy) * (2 * np.pi / 7.0)) > 0.55).astype(np.float32)
    img -= (lines * np.clip(shade - 0.35, 0, 1) * 70)[..., None]
    return np.clip(img, 0, 255).astype(np.uint8)


def fake_columns(h, w, seed=7):
    """Newspaper column texture (used under the dark look when no topic scans are given)."""
    img = Image.new("L", (w, h), 200)
    d = ImageDraw.Draw(img)
    r = np.random.default_rng(seed)
    colw, gap = 210, 26
    x = 30
    while x < w:
        y = 40
        while y < h:
            if r.random() < 0.06:
                d.rectangle([x, y, x + colw, y + 60], fill=90); y += 80; continue
            ln = colw * (0.55 + 0.45 * r.random()) if r.random() < 0.15 else colw
            d.rectangle([x, y, x + ln, y + 7], fill=70 + int(r.random() * 30)); y += 15
        x += colw + gap
    return np.array(img)


def treat(im, how, ink=(20, 20, 20)):
    """Photo treatments: bw | halftone | sepia | duo | none."""
    if how in (None, "none"):
        return im
    a = im.getchannel("A") if im.mode == "RGBA" else None
    g = np.array(im.convert("L")).astype(np.float32)
    lo, hi = np.percentile(g, 2), np.percentile(g, 98)
    g = np.clip((g - lo) / max(1, hi - lo) * 255, 0, 255)
    if how == "bw":
        out = Image.fromarray(g.astype(np.uint8)).convert("RGB")
    elif how == "sepia":
        t = g[..., None] / 255
        out = Image.fromarray((t * np.array([240, 222, 190]) + (1 - t) * np.array([40, 30, 22])).astype(np.uint8))
    elif how == "halftone":
        h, w = g.shape
        cell = max(5, int(max(h, w) / 170))
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        ang = math.radians(45)
        u = (xx * math.cos(ang) + yy * math.sin(ang)) / cell
        v = (-xx * math.sin(ang) + yy * math.cos(ang)) / cell
        dist = np.hypot(u - np.round(u), v - np.round(v)) / 0.7071  # 0 centre .. 1 corner
        dark = 1 - g / 255
        dots = (dist < np.sqrt(np.clip(dark, 0, 1)) * 1.02).astype(np.float32)
        dots = cv2.GaussianBlur(dots, (0, 0), 0.6)
        paper = np.array([236, 229, 212], np.float32)
        out = Image.fromarray((paper * (1 - dots[..., None]) + np.array(ink, np.float32) * dots[..., None]).astype(np.uint8))
    elif how == "duo":
        t = g[..., None] / 255
        out = Image.fromarray((t * np.array([235, 232, 225]) + (1 - t) * np.array([30, 34, 48])).astype(np.uint8))
    else:
        out = im.convert("RGB")
    out = out.convert("RGBA")
    if a is not None:
        out.putalpha(a)
    return out


def torn_mask(w, h, seed, edges="tb", amp=9):
    m = Image.new("L", (w, h), 255)
    d = ImageDraw.Draw(m)
    r = np.random.default_rng(seed)
    for e in edges:
        pts = []
        n = (w if e in "tb" else h) // 6
        for i in range(n + 1):
            j = amp * (0.4 + 0.6 * r.random())
            if e == "t": pts.append((i * w / n, j))
            if e == "b": pts.append((i * w / n, h - j))
            if e == "l": pts.append((j, i * h / n))
            if e == "r": pts.append((w - j, i * h / n))
        if e == "t": d.polygon([(0, 0)] + pts + [(w, 0)], fill=0)
        if e == "b": d.polygon([(0, h)] + pts + [(w, h)], fill=0)
        if e == "l": d.polygon([(0, 0)] + pts + [(0, h)], fill=0)
        if e == "r": d.polygon([(w, 0)] + pts + [(w, h)], fill=0)
    return m


# ======================================================================= sprites (item art, built once)
class Sprite:
    """Pre-rendered item art. s = cairo surface, k = sprite pixels per world pixel, wh = world size."""
    def __init__(self, im, k, shadow=True, glow=None):
        self.k = k
        self.s = surf(im)
        self.wh = (im.width / k, im.height / k)
        self.sh = None
        if shadow or glow:
            a = im.getchannel("A").filter(ImageFilter.GaussianBlur(max(2, 9 * k)))
            col = glow or (0, 0, 0)
            sh = Image.new("RGBA", im.size, col + (0,)); sh.putalpha(a)
            self.sh = surf(sh)


K = 1.5  # sprite oversampling so push-ins stay sharp


def frame_photo(im, frame, seed, label=None, look="desk"):
    """Add the physical object around a photo: print | polaroid | torn | cut | glow | none."""
    w, h = im.size
    if frame == "cut":  # paper cut-out sticker: white rim around the AI cut
        a = np.array(im.getchannel("A"))
        pad = max(8, int(0.022 * max(w, h)))
        big = cv2.copyMakeBorder(a, pad, pad, pad, pad, cv2.BORDER_CONSTANT, 0)
        rim = cv2.dilate(big, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * pad - 2, 2 * pad - 2)))
        rim = cv2.GaussianBlur(rim, (0, 0), 1.0)
        out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (246, 244, 238, 0))
        out.putalpha(Image.fromarray(rim))
        out.alpha_composite(im, (pad, pad))
        return out
    if frame in ("print", "polaroid"):
        b = max(10, int(0.035 * max(w, h)))
        bb = b * 4 if frame == "polaroid" else b
        out = Image.new("RGBA", (w + 2 * b, h + b + bb), (247, 245, 239, 255))
        out.alpha_composite(im.convert("RGBA"), (b, b))
        if label and frame == "polaroid":
            d = ImageDraw.Draw(out)
            f = font("marker", bb * 0.42)
            d.text((out.width / 2, h + b + bb * 0.5), label, font=f, fill=(30, 30, 34), anchor="mm")
        return out
    if frame == "torn":
        out = im.convert("RGBA")
        rim = torn_mask(w, h, seed, "tblr", amp=max(6, w // 70))
        inner = torn_mask(w, h, seed + 1, "tblr", amp=max(10, w // 45))
        paper = Image.new("RGBA", (w, h), (244, 240, 230, 255)); paper.putalpha(rim)
        im2 = out.copy(); im2.putalpha(Image.fromarray(np.minimum(np.array(inner), np.array(out.getchannel("A")))))
        paper.alpha_composite(im2)
        return paper
    return im.convert("RGBA")


def text_sprite(text, role, size, color, maxw=None, align="mm", spacing=1.08, k=K, stroke=0, stroke_col=(0, 0, 0)):
    f = font(role, size * k)
    lines = []
    for para in text.split("\n"):
        if not maxw:
            lines.append(para); continue
        cur = ""
        for wd in para.split():
            t = (cur + " " + wd).strip()
            if f.getlength(t) > maxw * k and cur:
                lines.append(cur); cur = wd
            else:
                cur = t
        lines.append(cur)
    asc, desc = f.getmetrics()
    lh = (asc + desc) * spacing
    tw = int(max(f.getlength(l) for l in lines)) + 4 + 2 * stroke
    th = int(lh * len(lines)) + 4 + 2 * stroke
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    boxes = []
    for i, l in enumerate(lines):
        x = (tw - f.getlength(l)) / 2 if align == "mm" else 2 + stroke
        d.text((x, 2 + stroke + i * lh), l, font=f, fill=color + (255,), stroke_width=int(stroke), stroke_fill=stroke_col)
        boxes.append((x, 2 + i * lh, f.getlength(l), lh, l))
    return im, boxes, f


# ======================================================================= timeline
class Timeline:
    def __init__(self, proj, story):
        self.words = []
        wf = proj / "audio" / "words.json"
        if wf.exists():
            self.words = json.load(open(wf))
            self.estimated = False
        else:  # before the voiceover: estimate 2.75 words/s, 0.3 s between lines (style frames, check)
            t = 0.25
            for i, line in enumerate(story.get("script", [])):
                for wd in line.split():
                    d = 0.1 + 0.045 * len(norm(wd))  # ~2.8 words/s, close to the TTS pace
                    self.words.append(dict(w=wd, s=t, e=t + d, line=i)); t += d + 0.03
                t += 0.3
            self.estimated = True
        self.end = (self.words[-1]["e"] if self.words else 10) + 0.9

    def line_start(self, i):
        for w in self.words:
            if w["line"] == i:
                return w["s"]
        raise KeyError(f"line {i} has no words")

    def find(self, word, t0, t1, nth=1):
        key = norm(word.split("#")[0])
        if "#" in word:
            nth = int(word.split("#")[1])
        k = 0
        for w in self.words:
            if t0 - 0.05 <= w["s"] < t1 and (norm(w["w"]) == key or (len(key) > 3 and norm(w["w"]).startswith(key))):
                k += 1
                if k == nth:
                    return w["s"]
        return None


# ======================================================================= the story
def scope_ids(shots):
    """Item ids are looked up globally (sprite cache, focus, match, arrow/circle/cross targets). An id used in more
    than one shot would make later shots draw the first shot's item, so such ids become "<shot>/<id>", and the
    references inside each shot (focus, from/to/target, match) are rewritten to match. Returns the renamed ids."""
    seen = {}
    for s in shots:
        for it in s.get("items", []):
            seen.setdefault(it["id"], set()).add(s["id"])
    dup = {i for i, ss in seen.items() if len(ss) > 1}
    if not dup:
        return []
    for k, s in enumerate(shots):
        local = {it["id"] for it in s.get("items", [])}
        fix = lambda r, sh=s, loc=local: f"{sh['id']}/{r}" if isinstance(r, str) and r in dup and r in loc else r
        for it in s.get("items", []):
            for key in ("from", "to", "target"):
                if key in it:
                    it[key] = fix(it[key])
        if "focus" in s:
            s["focus"] = fix(s["focus"])
        if s.get("match") and len(s["match"]) == 2:
            nxt = shots[k + 1] if k + 1 < len(shots) else None
            nloc = {it["id"] for it in nxt.get("items", [])} if nxt else set()
            b = s["match"][1]
            s["match"] = [fix(s["match"][0]), f"{nxt['id']}/{b}" if nxt and b in dup and b in nloc else b]
        for it in s.get("items", []):
            if it["id"] in dup:
                it["id"] = f"{s['id']}/{it['id']}"
    return sorted(dup)


class Story:
    def __init__(self, proj):
        self.proj = Path(proj)
        self.d = json.load(open(self.proj / "story.json"))
        self.renamed = scope_ids(self.d["shots"])
        self.look = self.d.get("look", "desk")
        self.L = LOOKS[self.look]
        self.accent = hexrgb(self.d.get("accent", "#f2c200"))
        self.red = hexrgb(self.d.get("marker", "#d3262b"))
        self.tl = Timeline(self.proj, self.d)
        self.warn = []
        self._timing()
        self.bg = Background(self)
        self.sprites = {}

    # ---- timing: shot starts on their line/word; items land 0.08 s before their word
    def _timing(self):
        shots = self.d["shots"]
        decor = self.d.get("decor", [])
        if decor and self.look in ("desk", "board"):  # set dressing: archival scraps half off the board edges
            r = np.random.default_rng(31)
            for k, s in enumerate(shots):
                if s.get("decor") is False or any(i.get("_decor") for i in s.get("items", [])):
                    continue
                spots = [(r.uniform(80, 300), r.uniform(1640, 1800)), (r.uniform(780, 1000), r.uniform(70, 170))]
                for j, (x, y) in enumerate(spots):
                    s.setdefault("items", []).insert(j, dict(id=f"{s.get('id', k)}_decor{j}", type="news", src=decor[(k + j) % len(decor)],
                                                         x=x, y=y, w=620, rot=r.uniform(-14, 14), at="+0", enter="none", d=0.8, _decor=True, crop=[0, 0.05, 1, 0.05 + 0.5 * self._aspect(decor[(k + j) % len(decor)])],
                                                         treat="sepia", sfx=False))
        for k, s in enumerate(shots):
            if k == 0:
                s["_t0"] = 0.0
            else:
                t = self.tl.line_start(s["line"]) if "line" in s else None
                if s.get("at"):
                    t2 = self.tl.find(s["at"], (t if t is not None else shots[k - 1]["_t0"]), 1e9)
                    if t2 is None:
                        self.warn.append(f"shot {s.get('id', k)}: start word '{s['at']}' not heard")
                    else:
                        t = t2
                s["_t0"] = max(shots[k - 1]["_t0"] + 0.6, (t or 0) - 0.12)
        for k, s in enumerate(shots):
            s["_t1"] = shots[k + 1]["_t0"] if k + 1 < len(shots) else self.tl.end
            s.setdefault("id", f"s{k + 1}")
            for j, it in enumerate(s.get("items", [])):
                it.setdefault("id", f"{s['id']}_{j}")
                it["_t"] = self.when(it.get("at"), s, f"{s['id']}/{it['id']}")
                if "exit_at" in it:
                    it["_exit"] = self.when(it["exit_at"], s, f"{it['id']}.exit")
                for hk in ("hl_at", "draw_at"):
                    if hk in it:
                        it["_" + hk] = [self.when(a, s, f"{it['id']}.{hk}") for a in it[hk]]
            cam = s.get("cam") or [{"x": 540, "y": 960, "z": 1.0}, {"x": 540, "y": 960, "z": 1.08}]
            if len(cam) == 1:
                cam = [cam[0], dict(cam[0], z=cam[0].get("z", 1) * 1.07)]
            for i, c in enumerate(cam):
                c["_t"] = s["_t0"] if i == 0 else (s["_t1"] if i == len(cam) - 1 and "at" not in c else self.when(c.get("at"), s, f"{s['id']}.cam"))
            s["_cam"] = cam

    def _aspect(self, name):  # width/height of an asset, so decor strips stay short
        im = self.asset(name)
        return min(0.95, im.width / im.height)

    def when(self, at, s, who):
        if at is None or at == "":
            return s["_t0"] + 0.05
        if isinstance(at, (int, float)):
            return s["_t0"] + float(at)
        if isinstance(at, str) and at.startswith("+"):
            return s["_t0"] + float(at[1:])
        t = self.tl.find(at, s["_t0"], s["_t1"])
        if t is None:
            self.warn.append(f"{who}: word '{at}' not found inside shot {s['id']} ({s['_t0']:.2f}-{s['_t1']:.2f}s)")
            return s["_t0"] + 0.2
        return max(s["_t0"] - 0.3, t - 0.08)

    def asset(self, name, cut=False):
        A = self.proj / "assets"
        if cut and (A / f"{name}.cut.png").exists():
            return Image.open(A / f"{name}.cut.png").convert("RGBA")
        for ext in ("png", "jpg", "jpeg", "webp"):
            if (A / f"{name}.{ext}").exists():
                return Image.open(A / f"{name}.{ext}").convert("RGBA")
        raise FileNotFoundError(f"asset '{name}' not in {A}")

    # ---- sprite builders
    def sprite(self, it):
        key = it["id"]
        if key in self.sprites:
            return self.sprites[key]
        T, look = it["type"], self.look
        sp = None
        seed = int(hashlib.md5(key.encode()).hexdigest()[:6], 16)
        if T in ("photo", "news"):
            frame = it.get("frame", "cut" if it.get("cut") else ("torn" if T == "news" else self.L["frame"]))
            im = self.asset(it["src"], cut=it.get("cut") or frame == "cut")
            if "crop" in it:
                x0, y0, x1, y1 = it["crop"]
                im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
            tw = int(it.get("w", 600) * K)
            th = int(im.height * tw / im.width)
            im = im.resize((tw, th), Image.LANCZOS)
            how = it.get("treat", "sepia" if T == "news" else self.L["treat"])
            if T == "news" and how == "sepia":
                g = np.array(im.convert("L")).astype(np.float32) / 255
                g = np.clip((g - 0.25) / 0.6, 0, 1)
                paper, ink = np.array([232, 220, 192]), np.array([40, 34, 28])
                im2 = Image.fromarray((g[..., None] * paper + (1 - g[..., None]) * ink).astype(np.uint8)).convert("RGBA")
                im2.putalpha(im.getchannel("A")); im = im2
            else:
                im = treat(im, how, self.L["ink"])
            fr = "none" if frame == "glow" else frame
            im = frame_photo(im, fr, seed, it.get("label"), look)
            sp = Sprite(im, K, shadow=frame != "glow", glow=(255, 250, 235) if frame == "glow" else None)
            sp.glow = frame == "glow"
            sp.hl = [tuple(r) for r in it.get("highlight", [])]  # fractions of the sprite
        elif T == "title":
            col = hexrgb(it["color"]) if "color" in it else self.L["text"]
            im, boxes, f = text_sprite(it["text"], it.get("font", "serif"), it.get("size", 120), col, it.get("maxw", 900))
            sp = Sprite(im, K, shadow=look == "dark")
            sp.boxes = boxes
        elif T == "quote":
            pad = 46 * K
            tim, boxes, f = text_sprite(it["text"], it.get("font", "caslon"), it.get("size", 46), (28, 26, 24), it.get("w", 760) - 92, align="l", spacing=1.25)
            card = Image.new("RGBA", (int(tim.width + 2 * pad), int(tim.height + 2 * pad)), (240, 234, 220, 255))
            card = Image.fromarray(paper_texture(card.height, card.width, (240, 234, 220), seed, 7)).convert("RGBA")
            card.alpha_composite(tim, (int(pad), int(pad)))
            if it.get("torn", True):
                card.putalpha(torn_mask(card.width, card.height, seed, "tb", amp=12))
            sp = Sprite(card, K)
            # highlight rectangles for the phrase (sprite px)
            sp.hl = []
            want = [norm(x) for x in it.get("hl", "").split() if norm(x)]
            toks = []  # (norm word, line box, start, end) in reading order
            for (x, y, lw, lh, line) in boxes:
                for m in re.finditer(r"\S+", line):
                    toks.append((norm(m.group()), (x, y, lh, line), m.start(), m.end()))
            if want:
                for i in range(len(toks) - len(want) + 1):
                    if [t[0] for t in toks[i:i + len(want)]] == want:
                        for tk, (x, y, lh, line), m0, m1 in toks[i:i + len(want)]:
                            x0 = x + f.getlength(line[:m0]); x1 = x + f.getlength(line[:m1])
                            sp.hl.append(((x0 + pad - 6) / card.width, (y + pad + lh * 0.08) / card.height,
                                          (x1 + pad + 6) / card.width, (y + pad + lh * 0.86) / card.height))
                        break
                else:
                    self.warn.append(f"{key}: highlight phrase not found in the quote text")
                sp.hl = merge_rects(sp.hl)
        elif T == "tag":
            style = it.get("style", "yellow")
            bg = {"yellow": self.accent, "black": (22, 22, 22), "white": (245, 243, 236), "red": self.red}[style]
            fg = (245, 243, 236) if style in ("black", "red") else (20, 20, 20)
            tim, _, _ = text_sprite(it["text"], it.get("font", "typewriter" if style != "yellow" else "sans-black"), it.get("size", 44), fg)
            px, py = 26 * K, 14 * K
            im = Image.new("RGBA", (int(tim.width + 2 * px), int(tim.height + 2 * py)), bg + (255,))
            im.alpha_composite(tim, (int(px), int(py)))
            if it.get("vertical"):
                im = im.rotate(90, expand=True)
            sp = Sprite(im, K)
            sp.tw = tim.width / K
        elif T == "date":
            big, _, _ = text_sprite(it["big"], it.get("font", "serif"), it.get("size", 300), hexrgb(it["color"]) if "color" in it else self.L["text"])
            sp = Sprite(big, K, shadow=look == "dark")
            if it.get("small"):
                lab = dict(id=key + "_lab", type="tag", text=it["small"], style="yellow", vertical=True, size=it.get("size", 300) * 0.16)
                self.sprites[lab["id"]] = self.sprite(lab)
                sp.lab = lab["id"]
        elif T == "number":
            sp = Sprite(Image.new("RGBA", (4, 4)), K, shadow=False)
        elif T == "splat":
            sz = int(it.get("w", 400) * K)
            im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            r = np.random.default_rng(seed); col = self.red + (235,)
            d.ellipse([sz * .3, sz * .3, sz * .7, sz * .68], fill=col)
            for _ in range(60):
                a, rr = r.random() * 6.28, sz * (0.18 + r.random() * 0.32)
                cx, cy = sz / 2 + math.cos(a) * rr, sz / 2 + math.sin(a) * rr
                s2 = sz * (0.01 + r.random() ** 3 * 0.07)
                d.ellipse([cx - s2, cy - s2, cx + s2, cy + s2], fill=col)
                d.line([sz / 2, sz / 2, cx, cy], fill=col, width=max(1, int(s2 * 0.9)))
            im = im.filter(ImageFilter.GaussianBlur(1.2))
            sp = Sprite(im, K, shadow=False)
        elif T == "tape":
            w_, h_ = int(it.get("w", 180) * K), int(it.get("h", 54) * K)
            im = Image.new("RGBA", (w_, h_), (228, 214, 178, 200))
            im.putalpha(Image.fromarray(np.minimum(np.array(torn_mask(w_, h_, seed, "lr", amp=7)), 200).astype(np.uint8)))
            sp = Sprite(im, K, shadow=False)
        elif T == "disc":
            r_ = int(it.get("r", 300) * K)
            im = Image.new("RGBA", (2 * r_ + 4, 2 * r_ + 4)); ImageDraw.Draw(im).ellipse([2, 2, 2 * r_ + 2, 2 * r_ + 2], fill=(hexrgb(it["color"]) if "color" in it else self.accent) + (255,))
            sp = Sprite(im, K, shadow=False)
        elif T == "box":
            im = Image.new("RGBA", (int(it.get("w", 400) * K), int(it.get("h", 200) * K)), (hexrgb(it["color"]) if "color" in it else self.accent) + (255,))
            sp = Sprite(im, K, shadow=it.get("shadow", False))
        elif T == "pin":
            sp = Sprite(Image.new("RGBA", (4, 4)), K, shadow=False)
            if it.get("label"):
                lab = dict(id=key + "_lab", type="tag", text=it["label"], style=it.get("style", "black"), size=34)
                self.sprites[lab["id"]] = self.sprite(lab); sp.lab = lab["id"]
        else:  # draw-on strokes have no sprite
            sp = None
        self.sprites[key] = sp
        return sp

    def item(self, iid):
        for s in self.d["shots"]:
            for it in s.get("items", []):
                if it["id"] == iid:
                    return it
        raise KeyError(iid)


def merge_rects(rs):
    out = []
    for r in sorted(rs, key=lambda r: (round(r[1], 3), r[0])):
        if out and abs(out[-1][1] - r[1]) < 1e-3 and r[0] - out[-1][2] < 0.03:
            out[-1] = (out[-1][0], out[-1][1], r[2], out[-1][3])
        else:
            out.append(r)
    return out


# ======================================================================= backgrounds (layered, never flat)
class Background:
    BW, BH = int(W * 1.45), int(H * 1.45)

    def __init__(self, st):
        self.st, self.look = st, st.look
        cache = st.proj / "cache"; cache.mkdir(exist_ok=True)
        key = hashlib.md5(json.dumps([self.look, st.d.get("bg", []), st.d.get("bg_seed", 0)]).encode()).hexdigest()[:10]
        f = cache / f"bg_{key}.png"
        if f.exists():
            base = np.array(Image.open(f))
        else:
            base = self.build(st)
            Image.fromarray(base).save(f)
        self.base = surf(Image.fromarray(base).convert("RGBA"))
        self.over = []
        r = np.random.default_rng(11)
        if self.look == "dark":  # animated dust & scratches, 3 frames cycled (film flicker)
            for k in range(3):
                m = np.zeros((H, W), np.uint8)
                for _ in range(260):
                    x, y = int(r.random() * W), int(r.random() * H)
                    cv2.circle(m, (x, y), int(1 + r.random() ** 4 * 4), int(90 + r.random() * 120), -1, cv2.LINE_AA)
                for _ in range(5):
                    x = int(r.random() * W)
                    cv2.line(m, (x, 0), (x + int(r.random() * 40 - 20), H), 60, 1, cv2.LINE_AA)
                im = Image.new("RGBA", (W, H), (230, 226, 215, 0)); im.putalpha(Image.fromarray(m))
                self.over.append(surf(im))
        if self.look == "desk":  # window-blind shadow bands, slid slowly over everything
            bw, bh = int(W * 1.8), int(H * 1.8)
            m = np.zeros((bh, bw), np.float32)
            yy = np.arange(bh, dtype=np.float32)[:, None]
            xx = np.arange(bw, dtype=np.float32)[None, :]
            ph = (yy * math.cos(0.5) + xx * math.sin(0.5)) % 150
            band = np.clip((np.abs(ph - 75) - 22) / 18, 0, 1)
            m = band * np.clip(noise(bh, bw, 300, 4) * 1.4, 0.55, 1)
            m = cv2.GaussianBlur(m, (0, 0), 6)
            im = Image.new("RGBA", (bw, bh), (18, 20, 34, 0)); im.putalpha(Image.fromarray((m * 92).astype(np.uint8)))
            self.blinds = surf(im)

    def build(self, st):
        bw, bh = self.BW, self.BH
        if self.look == "desk":
            return paper_texture(bh, bw, (204, 204, 199), 2, 9)
        if self.look == "board":
            return cork(bh, bw)
        if self.look == "engraving":
            return engraving_paper(bh, bw)
        # dark layered: topic images, grey-tinted (blacks lifted to dark grey, whites only slightly bright), collaged
        canvas = np.full((bh, bw), 34, np.float32)
        names = st.d.get("bg", [])
        r = np.random.default_rng(st.d.get("bg_seed", 0))
        layers = []
        for n in names:
            try:
                layers.append(np.array(st.asset(n).convert("L")).astype(np.float32))
            except FileNotFoundError:
                st.warn.append(f"bg image '{n}' missing")
        if not layers:
            layers = [fake_columns(bh, bw).astype(np.float32)]
        slots = [(0.0, 0.0, 1.0, 0.55), (0.0, 0.42, 1.0, 1.0), (0.1, 0.25, 0.9, 0.75)]
        for i, g in enumerate(layers[:3]):
            x0, y0, x1, y1 = slots[i % 3]
            tw, th = int((x1 - x0) * bw), int((y1 - y0) * bh)
            s = max(tw / g.shape[1], th / g.shape[0])
            g = cv2.resize(g, (int(g.shape[1] * s) + 1, int(g.shape[0] * s) + 1), interpolation=cv2.INTER_AREA)
            oy, ox = (g.shape[0] - th) // 2, (g.shape[1] - tw) // 2
            g = g[oy:oy + th, ox:ox + tw]
            lo, hi = np.percentile(g, 3), np.percentile(g, 97)
            g = 40 + np.clip((g - lo) / max(1, hi - lo), 0, 1) * 92  # tint: black -> dark grey 40, white -> 132 (subtle)
            fy = np.minimum(np.linspace(0, 1, th) / 0.18, 1) * np.minimum(np.linspace(1, 0, th) / 0.18, 1)
            fx = np.minimum(np.linspace(0, 1, tw) / 0.12, 1) * np.minimum(np.linspace(1, 0, tw) / 0.12, 1)
            a = (fy[:, None] * fx[None, :]) * (0.9 if i < 2 else 0.45)
            Y0, X0 = int(y0 * bh), int(x0 * bw)
            reg = canvas[Y0:Y0 + th, X0:X0 + tw]
            canvas[Y0:Y0 + th, X0:X0 + tw] = reg * (1 - a) + np.maximum(reg, g) * a
        tex = noise(bh, bw, 3, 9) * 14 - 7 + noise(bh, bw, 120, 10) * 22 - 11
        canvas = np.clip(canvas + tex, 0, 255)
        warm = np.stack([canvas * 0.97, canvas * 0.985, canvas], -1)  # BGR-ish cool cast is applied later; keep near neutral
        return warm[..., ::-1].astype(np.uint8)

    def draw(self, ctx, cam, t):
        x, y, z = cam
        d = 0.4  # background depth: moves less than the items (parallax)
        zf = z ** d
        ox, oy = (x - C[0]) * d, (y - C[1]) * d
        drift = math.sin(t * 0.21) * 14, math.cos(t * 0.17) * 10
        ctx.save()
        ctx.translate(C[0], C[1]); ctx.scale(zf, zf)
        ctx.translate(-self.BW / 2 - ox + drift[0], -self.BH / 2 - oy + drift[1])
        ctx.set_source_surface(self.base, 0, 0); ctx.get_source().set_filter(cairo.FILTER_GOOD); ctx.paint()
        ctx.restore()

    def overlay(self, ctx, cam, t):
        if self.look == "dark" and self.over:
            ctx.set_source_surface(self.over[int(t * FPS / 4) % 3], 0, 0); ctx.paint_with_alpha(0.55)
        if self.look == "desk":
            x, y, z = cam
            ctx.save()
            ctx.translate(-W * 0.4 + math.sin(t * 0.13) * 60 - (x - C[0]) * 0.5, -H * 0.4 + t * 6 - (y - C[1]) * 0.5)
            ctx.set_source_surface(self.blinds, 0, 0); ctx.paint()
            ctx.restore()


# ======================================================================= frame renderer
class Renderer:
    def __init__(self, st):
        self.st = st
        self.vig = self._vignette()
        r = np.random.default_rng(2)
        self.grain = [np.clip(r.normal(128, 22, (H // 2, W // 2)), 0, 255).astype(np.uint8) for _ in range(4)]
        self.subs = self._sub_phrases()
        self._subcache = {}

    def _vignette(self):
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.hypot((xx - W / 2) / (W * 0.75), (yy - H / 2) / (H * 0.68))
        k = {"dark": 0.55, "desk": 0.28, "board": 0.45, "engraving": 0.18}[self.st.look]
        v = np.clip(1 - k * d ** 2.2, 0, 1)
        return cv2.merge([(v * 255).astype(np.uint8)] * 3)

    # ---------- camera
    def cam(self, s, t):
        ks = s["_cam"]
        if t <= ks[0]["_t"]:
            c = ks[0]
        else:
            c = ks[-1]
            for a, b in zip(ks, ks[1:]):
                if t < b["_t"]:
                    u = (t - a["_t"]) / max(1e-3, b["_t"] - a["_t"])
                    e = ease(u) * 0.75 + u * 0.25  # mostly eased, never fully stops (constant motion)
                    c = {k: a.get(k, dflt) + (b.get(k, dflt) - a.get(k, dflt)) * e for k, dflt in (("x", 540), ("y", 960), ("z", 1.0))}
                    break
        return np.array([c.get("x", 540), c.get("y", 960), c.get("z", 1.0)], np.float64)

    def world_to_screen(self, p, cam, depth=1.0):
        x, y, z = cam
        zf = z ** depth
        return (np.array(p) - (C + (np.array([x, y]) - C) * depth)) * zf + C, zf

    # ---------- one shot to a cairo context
    def draw_shot(self, ctx, s, t, cam_mul=None):
        st = self.st
        cam = self.cam(s, t)
        if cam_mul is not None:  # transitions: extra zoom about a screen point
            m, fx, fy = cam_mul
            cam = np.array([cam[0] + (fx - C[0]) / cam[2] * (1 - 1 / m), cam[1] + (fy - C[1]) / cam[2] * (1 - 1 / m), cam[2] * m])
        st.bg.draw(ctx, cam, t)
        for it in s.get("items", []):
            self.draw_item(ctx, s, it, t, cam)
        st.bg.overlay(ctx, cam, t)
        return cam

    def anim(self, it, t):
        """Entrance state: (alpha, scale, dx, dy, drot, shadow_lift, progress)."""
        t0 = it["_t"]
        dt = t - t0
        en = it.get("enter", default_enter(it, self.st.look))
        dur = it.get("dur", {"drop": 0.38, "pop": 0.32, "slam": 0.26, "fade": 0.35, "wipe": 0.5, "type": None, "draw": 0.55}.get(en.split("-")[0], 0.42))
        if en == "type":
            dur = 0.035 * len(it.get("text", "x")) + 0.1
        if dt < 0:
            return None
        u = min(1, dt / dur) if dur else 1
        a, sc, dx, dy, dr, lift, p = 1, 1, 0, 0, 0, 0, 1
        if en == "drop":  # paper placed onto the desk: from slightly above, settles with a soft shadow
            e = out_cubic(u); sc = 1.14 - 0.14 * e; a = min(1, u * 3); dr = (1 - e) * 4; lift = 1 - e
        elif en == "pop":
            sc = out_back(u, 2.2); a = min(1, u * 4)
        elif en == "slam":
            e = out_cubic(u); sc = 1.5 - 0.5 * e; a = min(1, u * 5)
        elif en == "fade":
            a = ease(u)
        elif en.startswith("slide"):
            e = out_cubic(u); dist = it.get("dist", 1300)
            vx, vy = {"slide-l": (-1, 0), "slide-r": (1, 0), "slide-u": (0, -1), "slide-d": (0, 1), "slide": (1, 0)}[en]
            dx, dy = vx * dist * (1 - e), vy * dist * (1 - e); dr = (1 - e) * 3 * (vx or vy)
        elif en in ("wipe", "type", "draw"):
            p = out_cubic(u) if en != "type" else u
        if en == "none":
            a, lift = 1, 0
        if it.get("exit_at") is not None and t > it["_exit"]:
            a *= max(0, 1 - (t - it["_exit"]) / 0.25)
        # idle float: paper never quite still
        ph = (hash(it["id"]) % 628) / 100
        dx += math.sin(t * 0.9 + ph) * 2.2; dy += math.cos(t * 0.7 + ph) * 2.0
        dr += math.sin(t * 0.5 + ph) * 0.25
        return a, sc, dx, dy, dr, lift, p

    def draw_item(self, ctx, s, it, t, cam):
        st = self.st
        T = it["type"]
        A = self.anim(it, t)
        if A is None:
            return
        a, sc, dx, dy, dr, lift, p = A
        if a <= 0.01:
            return
        depth = it.get("d", 1.0)
        pos, zf = self.world_to_screen((it.get("x", 540) + dx, it.get("y", 960) + dy), cam, depth)
        rot = math.radians(it.get("rot", 0) + dr)
        if T in ("circle", "arrow", "underline", "string", "scribble", "cross"):
            return self.draw_stroke(ctx, it, t, cam, p, a)
        if T == "number":
            return self.draw_number(ctx, it, t, pos, zf * sc, rot, a)
        if T == "pin":
            return self.draw_pin(ctx, it, t, pos, zf, a, lift)
        sp = st.sprite(it)
        if sp is None:
            return
        w, h = sp.wh
        ctx.save()
        ctx.translate(*pos); ctx.rotate(rot); ctx.scale(zf * sc, zf * sc)
        # shadow
        if sp.sh is not None and it.get("shadow", True):
            if getattr(sp, "glow", False):
                ctx.save(); ctx.scale(1 / sp.k, 1 / sp.k)
                ctx.set_source_surface(sp.sh, -sp.s.get_width() / 2, -sp.s.get_height() / 2); ctx.paint_with_alpha(a * 0.35)
                ctx.restore()
            else:
                off = 7 + 26 * lift
                ctx.save(); ctx.translate(off * 0.6, off); ctx.scale(1 / sp.k, 1 / sp.k)
                ctx.set_source_surface(sp.sh, -sp.s.get_width() / 2, -sp.s.get_height() / 2)
                ctx.paint_with_alpha(a * st.L["shadow"] * (1 - 0.4 * lift))
                ctx.restore()
        ctx.save(); ctx.scale(1 / sp.k, 1 / sp.k)
        sw, shh = sp.s.get_width(), sp.s.get_height()
        if it.get("enter") in ("wipe", "type") or (T == "title" and it.get("enter", "wipe") in ("wipe", "type")):
            ctx.rectangle(-sw / 2, -shh / 2, self.reveal_w(sp, it, p) * sp.k, shh); ctx.clip()
        ctx.set_source_surface(sp.s, -sw / 2, -shh / 2); ctx.get_source().set_filter(cairo.FILTER_GOOD)
        ctx.paint_with_alpha(a)
        ctx.restore()
        # highlighter sweeps (multiply), each on its own word
        hls = getattr(sp, "hl", None)
        if hls:
            times = it.get("_hl_at") or [it["_t"] + 0.45 + 0.5 * i for i in range(len(hls))]
            ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY)
            for r, th in zip(hls, times):
                q = out_cubic((t - th) / 0.45)
                if q <= 0:
                    continue
                x0, y0, x1, y1 = (r[0] - .5) * w, (r[1] - .5) * h, (r[2] - .5) * w, (r[3] - .5) * h
                ctx.set_source_rgba(*(c / 255 for c in st.accent), 0.92 * a)
                ctx.move_to(x0, y0 + 2); ctx.line_to(x0 + (x1 - x0) * q, y0); ctx.line_to(x0 + (x1 - x0) * q, y1); ctx.line_to(x0, y1 - 2)
                ctx.close_path(); ctx.fill()
            ctx.restore()
        ctx.restore()
        if it.get("tape"):  # masking tape across the top edge, lands just after the item
            tp = st.sprite(dict(id="_tape", type="tape", w=170, h=50))
            ta = out_cubic((t - it["_t"] - 0.12) / 0.2)
            if ta > 0:
                ctx.save(); ctx.translate(*pos); ctx.rotate(rot); ctx.scale(zf * sc, zf * sc)
                ctx.translate(0, -h / 2 + 4); ctx.rotate(math.radians(-4 + (hash(it["id"]) % 7))); ctx.scale(1 / tp.k, 1 / tp.k)
                ctx.set_source_surface(tp.s, -tp.s.get_width() / 2, -tp.s.get_height() / 2); ctx.paint_with_alpha(a * ta)
                ctx.restore()
        if T == "date" and getattr(sp, "lab", None):  # vertical yellow label beside the big numerals
            lab = st.sprites[sp.lab]
            la = out_cubic((t - it["_t"] - 0.25) / 0.35)
            if la > 0:
                ctx.save(); ctx.translate(*pos); ctx.rotate(rot); ctx.scale(zf, zf)
                ctx.translate(w / 2 + lab.wh[0] / 2 + 14, -h * 0.02 + (1 - la) * 120)
                ctx.scale(1 / lab.k, 1 / lab.k)
                ctx.set_source_surface(lab.s, -lab.s.get_width() / 2, -lab.s.get_height() / 2); ctx.paint_with_alpha(la)
                ctx.restore()

    def reveal_w(self, sp, it, p):
        w = sp.wh[0]
        if it.get("enter") == "type":
            return w * p + 2
        return w * p + 2

    def draw_number(self, ctx, it, t, pos, scale, rot, a):
        """Big number card counting up to its value on the word (Vox data beat)."""
        st = self.st
        val = it["value"]
        digits = re.sub(r"[^\d.]", "", val)
        q = out_cubic((t - it["_t"]) / it.get("count", 0.9))
        if digits and it.get("count", 0.9) > 0 and q < 1:
            v = float(digits) * q
            dec = len(digits.split(".")[1]) if "." in digits else 0
            body = f"{v:,.{dec}f}" if "," in val or v >= 10000 else f"{v:.{dec}f}"
            shown = re.sub(r"[\d.,]+", body, val, count=1)
        else:
            shown = val
        col = hexrgb(it["color"]) if "color" in it else st.L["text"]
        key = (shown, it.get("size", 220), col, it.get("font", "serif"))
        if key not in self._subcache:
            im, _, _ = text_sprite(shown, it.get("font", "serif"), it.get("size", 220), col)
            self._subcache[key] = Sprite(im, K, shadow=st.look == "dark")
        sp = self._subcache[key]
        ctx.save(); ctx.translate(*pos); ctx.rotate(rot); ctx.scale(scale / sp.k, scale / sp.k)
        ctx.set_source_surface(sp.s, -sp.s.get_width() / 2, -sp.s.get_height() / 2); ctx.paint_with_alpha(a)
        ctx.restore()
        if it.get("label"):
            lk = ("lab", it["label"], col)
            if lk not in self._subcache:
                im, _, _ = text_sprite(it["label"], it.get("label_font", "sans"), it.get("label_size", 52), col, 860)
                self._subcache[lk] = Sprite(im, K, shadow=False)
            l = self._subcache[lk]
            la = out_cubic((t - it["_t"] - 0.2) / 0.4)
            ctx.save(); ctx.translate(*pos); ctx.rotate(rot); ctx.scale(scale / l.k, scale / l.k)
            ctx.translate(-l.s.get_width() / 2, sp.s.get_height() * 0.5 + 10 * l.k + (1 - la) * 40)
            ctx.set_source_surface(l.s, 0, 0); ctx.paint_with_alpha(a * la)
            ctx.restore()

    def draw_pin(self, ctx, it, t, pos, zf, a, lift):
        st = self.st
        q = out_back((t - it["_t"]) / 0.35, 2.4)
        if q <= 0:
            return
        x, y = pos[0], pos[1] - (1 - min(1, q)) * 60 * zf
        r = 22 * zf * min(1.2, q)
        col = hexrgb(it["color"]) if "color" in it else st.red
        ctx.save()
        ctx.set_source_rgba(0, 0, 0, 0.35 * a); ctx.arc(pos[0] + 6, pos[1] + 6, r * 0.5, 0, 6.283); ctx.fill()
        ctx.set_source_rgba(*(c / 255 for c in col), a)
        ctx.move_to(x, y); ctx.line_to(x - r * 0.8, y - r * 1.6); ctx.arc(x, y - r * 1.9, r, math.pi * 0.85, math.pi * 2.15); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.9 * a); ctx.arc(x, y - r * 1.9, r * 0.38, 0, 6.283); ctx.fill()
        ctx.restore()
        if getattr(st.sprite(it), "lab", None):
            lab = st.sprites[st.sprite(it).lab]
            la = out_cubic((t - it["_t"] - 0.15) / 0.3)
            ctx.save(); ctx.translate(x + r * 1.4 + lab.wh[0] * zf / 2, y - r * 1.9); ctx.scale(zf / lab.k, zf / lab.k)
            ctx.set_source_surface(lab.s, -lab.s.get_width() / 2, -lab.s.get_height() / 2); ctx.paint_with_alpha(la * a)
            ctx.restore()

    # ---------- marker strokes: circle | underline | arrow | string | scribble | cross
    def target_box(self, ref, cam):
        it = self.st.item(ref)
        sp = self.st.sprite(it)
        w, h = (sp.wh if sp is not None else (120, 120))
        return np.array([it.get("x", 540), it.get("y", 960)]), w, h

    def draw_stroke(self, ctx, it, t, cam, p, a):
        st = self.st
        T = it["type"]
        col = hexrgb(it["color"]) if "color" in it else (st.red if T != "underline" else st.accent)
        seed = int(hashlib.md5(it["id"].encode()).hexdigest()[:6], 16)
        r = np.random.default_rng(seed)
        pts = []
        if T == "circle":
            if "target" in it:
                c, w, h = self.target_box(it["target"], cam)
                rx, ry = it.get("rx", w * 0.6), it.get("ry", h * 0.6)
                c = c + np.array(it.get("off", [0, 0]))
            else:
                c, rx, ry = np.array([it["x"], it["y"]]), it.get("rx", 200), it.get("ry", 140)
            turns = 1.12
            for i in range(90):
                u = i / 89 * turns
                ang = -2.2 + u * 2 * math.pi
                wob = 1 + 0.05 * math.sin(u * 9 + seed) + 0.04 * u
                pts.append(c + np.array([math.cos(ang) * rx * wob, math.sin(ang) * ry * wob]))
        elif T in ("arrow", "string"):
            def P(v):
                if isinstance(v, str):
                    c, w, h = self.target_box(v, cam); return c
                return np.array(v, float)
            p0, p1 = P(it["from"]), P(it["to"])
            mid = (p0 + p1) / 2
            nrm = np.array([-(p1 - p0)[1], (p1 - p0)[0]]) / (np.linalg.norm(p1 - p0) + 1e-6)
            bend = it.get("bend", 0.18 if T == "arrow" else 0) * np.linalg.norm(p1 - p0)
            if T == "string":
                ctrl = mid + np.array([0, np.linalg.norm(p1 - p0) * it.get("sag", 0.08)])
            else:
                ctrl = mid + nrm * bend
            for i in range(60):
                u = i / 59
                pts.append((1 - u) ** 2 * p0 + 2 * (1 - u) * u * ctrl + u ** 2 * p1)
        elif T in ("underline", "scribble"):
            x0, x1, y = it["x0"], it["x1"], it["y"]
            n = 40
            for i in range(n):
                u = i / (n - 1)
                pts.append(np.array([x0 + (x1 - x0) * u, y + math.sin(u * 7 + seed) * 4 + (u - .5) * it.get("tilt", -8)]))
        elif T == "cross":
            c, w, h = (self.target_box(it["target"], cam) if "target" in it else (np.array([it["x"], it["y"]]), it.get("w", 200), it.get("h", 200)))
            pts = [c + np.array([-w * .45, -h * .45]), c + np.array([w * .45, h * .45])]
        if not pts:
            return
        n = max(2, int(len(pts) * p))
        S = [self.world_to_screen(q, cam, it.get("d", 1.0))[0] for q in pts[:n]]
        zf = cam[2] ** it.get("d", 1.0)
        ctx.save()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        lw = it.get("width", 11 if T != "string" else 5) * zf
        if T == "underline":
            ctx.set_operator(cairo.OPERATOR_MULTIPLY); lw = it.get("width", 34) * zf
        ctx.set_source_rgba(*(c / 255 for c in col), a * (0.95 if T != "underline" else 0.9))
        ctx.set_line_width(lw)
        ctx.move_to(*S[0])
        for q in S[1:]:
            ctx.line_to(*q)
        ctx.stroke()
        if T == "cross" and p > 0.5:
            q2 = min(1, (p - 0.5) * 2)
            a2 = self.world_to_screen(c + np.array([w * .45, -h * .45]), cam)[0]
            b2 = self.world_to_screen(c + np.array([w * .45 - w * .9 * q2, -h * .45 + h * .9 * q2]), cam)[0]
            ctx.move_to(*a2); ctx.line_to(*b2); ctx.stroke()
        if T == "arrow" and p > 0.92 and len(S) > 3:
            d = S[-1] - S[-4]; d = d / (np.linalg.norm(d) + 1e-6)
            nn = np.array([-d[1], d[0]]); L = 34 * zf
            ctx.move_to(*(S[-1] - d * L + nn * L * 0.6)); ctx.line_to(*S[-1]); ctx.line_to(*(S[-1] - d * L - nn * L * 0.6)); ctx.stroke()
        if T == "string":  # push pins at both ends
            for q in (S[0], self.world_to_screen(pts[-1], cam)[0]):
                ctx.set_source_rgba(0.75, 0.1, 0.1, a); ctx.arc(q[0], q[1], 11 * zf, 0, 6.283); ctx.fill()
                ctx.set_source_rgba(1, 1, 1, 0.5 * a); ctx.arc(q[0] - 3 * zf, q[1] - 3 * zf, 3.5 * zf, 0, 6.283); ctx.fill()
        ctx.restore()

    # ---------- subtitles (Vox subtitle: small clean words in a dark box, low-centre)
    def _sub_phrases(self):
        out, cur = [], []
        ws = self.st.tl.words
        for i, w in enumerate(ws):
            cur.append(w)
            txt = " ".join(x["w"] for x in cur)
            nxt = ws[i + 1] if i + 1 < len(ws) else None
            brk = (nxt is None or nxt["line"] != w["line"] or len(txt) > 30 or re.search(r"[.,;:!?]$", w["w"]) and len(cur) >= 3
                   or (nxt and nxt["s"] - w["e"] > 0.35))
            if brk:
                out.append((cur[0]["s"], (nxt["s"] if nxt and nxt["line"] == w["line"] else w["e"] + 0.25), txt)); cur = []
        return out

    def draw_subs(self, ctx, t):
        mode = self.st.d.get("subs", "low")
        if mode == "off":
            return
        for s0, s1, txt in self.subs:
            if s0 - 0.05 <= t < s1:
                if txt not in self._subcache:
                    im, _, _ = text_sprite(txt.replace("*", ""), "sans", 38, (245, 244, 240))
                    px, py = 22 * K, 12 * K
                    box = Image.new("RGBA", (int(im.width + 2 * px), int(im.height + 2 * py)), (14, 14, 16, 205))
                    box.alpha_composite(im, (int(px), int(py)))
                    self._subcache[txt] = Sprite(box, K, shadow=False)
                sp = self._subcache[txt]
                y = SUB_Y if mode == "low" else 330
                ctx.save(); ctx.translate(C[0], y); ctx.scale(1 / sp.k, 1 / sp.k)
                ctx.set_source_surface(sp.s, -sp.s.get_width() / 2, -sp.s.get_height() / 2); ctx.paint()
                ctx.restore()
                return

    # ---------- full frame with transitions
    def shot_at(self, t):
        S = self.st.d["shots"]
        for k, s in enumerate(S):
            if t < s["_t1"] or k == len(S) - 1:
                return k
        return len(S) - 1

    def render_shot(self, s, t, cam_mul=None):
        sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(sf)
        self.draw_shot(ctx, s, t, cam_mul)
        sf.flush()
        return np.ndarray((H, W, 4), np.uint8, sf.get_data()).copy()[..., :3]

    def focus_point(self, s, t):
        f = s.get("focus")
        if not f:
            return C.copy()
        it = self.st.item(f)
        return self.world_to_screen((it.get("x", 540), it.get("y", 960)), self.cam(s, t), it.get("d", 1.0))[0]

    def frame(self, t, subs=True, post=True):
        S = self.st.d["shots"]
        k = self.shot_at(t)
        s = S[k]
        img = None
        TD = {"slide": 0.42, "slide-up": 0.42, "zoom": 0.55, "whip": 0.3, "match": 0, "cut": 0, "flash": 0.25}
        # transition into the next shot (centred on the boundary) or out of the previous one
        for a, b in ((k, k + 1), (k - 1, k)):
            if a < 0 or b >= len(S):
                continue
            A, B = S[a], S[b]
            kind = A.get("out", "slide")
            d = TD.get(kind, 0.4)
            bt = A["_t1"]
            if d and bt - d / 2 <= t < bt + d / 2:
                u = (t - (bt - d / 2)) / d
                img = self.transition(kind, A, B, t, u)
                break
        if img is None:
            if k > 0 and S[k - 1].get("out") == "match" and S[k - 1].get("match"):
                img = self.render_match(S[k - 1], s, t)
            else:
                img = self.render_shot(s, t)
            if k > 0 and S[k - 1].get("out") == "flash" and t - s["_t0"] < 0.2:
                q = 1 - (t - s["_t0"]) / 0.2
                img = cv2.addWeighted(img, 1 - q, np.full_like(img, 245), q, 0)
        if post:
            img = self.post(img, t)
        if subs:
            sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            arr = np.ndarray((H, W, 4), np.uint8, sf.get_data())
            arr[..., :3] = img; arr[..., 3] = 255
            sf.mark_dirty()
            ctx = cairo.Context(sf)
            self.draw_subs(ctx, t)
            sf.flush()
            img = arr[..., :3].copy()
        return img

    def render_match(self, A, B, t):
        """Match cut: B's matching item lands exactly where A's was on screen at the cut."""
        ia, ib = self.st.item(A["match"][0]), self.st.item(A["match"][1])
        pa = self.world_to_screen((ia["x"], ia["y"]), self.cam(A, A["_t1"]), ia.get("d", 1))[0]
        camb = self.cam(B, B["_t0"])
        pb = self.world_to_screen((ib["x"], ib["y"]), camb, ib.get("d", 1))[0]
        off = pb - pa
        fade = ease(max(0.0, 1 - (t - B["_t0"]) / 1.2))  # sits exactly on A's spot at the cut, eases home over 1.2 s
        sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(sf)
        ctx.translate(-off[0] * fade, -off[1] * fade)
        self.draw_shot(ctx, B, t)
        sf.flush()
        return np.ndarray((H, W, 4), np.uint8, sf.get_data()).copy()[..., :3]

    def transition(self, kind, A, B, t, u):
        e = ease(u)
        if kind in ("slide", "slide-up", "whip"):
            a = self.render_shot(A, t)
            b = self.render_shot(B, max(t, B["_t0"]))
            if kind == "slide":
                dx = int(W * e)
                out = np.empty_like(a); out[:, :W - dx] = a[:, dx:]; out[:, W - dx:] = b[:, :dx]
                k = int(abs(math.sin(math.pi * u)) * 70) | 1
                return cv2.blur(out, (k, 1)) if k > 3 else out
            dy = int(H * e)
            out = np.empty_like(a); out[:H - dy] = a[dy:]; out[H - dy:] = b[:dy]
            k = int(abs(math.sin(math.pi * u)) * (120 if kind == "whip" else 70)) | 1
            return cv2.blur(out, (1, k)) if k > 3 else out
        if kind == "zoom":  # zoom-through: push into A's focus while B grows out of it
            f = self.focus_point(A, A["_t1"])
            ma = 1 + 5.5 * e ** 2
            a = self.render_shot(A, t, (ma, f[0], f[1]))
            if u < 0.35:
                out = a
            else:
                v = (u - 0.35) / 0.65
                mb = 0.45 + 0.55 * out_cubic(v)
                b = self.render_shot(B, max(t, B["_t0"]))
                M = cv2.getRotationMatrix2D((float(f[0]), float(f[1])), 0, mb)
                M[:, 2] += (C - f) * out_cubic(v)
                bb = cv2.warpAffine(b, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                al = min(1, v * 2.2)
                out = cv2.addWeighted(a, 1 - al, bb, al, 0)
            sp = math.sin(math.pi * u)
            if sp > 0.3:  # cheap radial blur: average of slightly scaled copies about the focus
                acc = out.astype(np.uint16)
                for g in (0.03, 0.06):
                    M = cv2.getRotationMatrix2D((float(f[0]), float(f[1])), 0, 1 + g * sp)
                    acc += cv2.warpAffine(out, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
                out = (acc // 3).astype(np.uint8)
            return out
        if kind == "flash":
            return self.render_shot(A if u < 0.5 else B, t)
        return self.render_shot(A if t < A["_t1"] else B, t)

    def post(self, img, t):
        img = cv2.multiply(img, self.vig, scale=1 / 255)
        g = cv2.resize(self.grain[int(t * FPS) % 4], (W, H), interpolation=cv2.INTER_LINEAR)
        amt = {"dark": 0.10, "desk": 0.06, "board": 0.07, "engraving": 0.05}[self.st.look]
        img = cv2.addWeighted(img, 1.0, cv2.merge([g, g, g]), amt, -128 * amt)
        return img


def default_enter(it, look):
    return {"photo": "drop", "news": "slide-u", "quote": "drop", "title": "wipe", "tag": "pop", "date": "slam", "number": "slam",
            "splat": "pop", "tape": "pop", "disc": "pop", "box": "wipe", "circle": "draw", "arrow": "draw", "underline": "draw",
            "string": "draw", "scribble": "draw", "cross": "draw", "pin": "pop"}.get(it["type"], "drop")


def item_size(st, it):
    """World-space (w, h) of an item when fully in, label included. None for strokes."""
    T = it["type"]
    if T == "number":
        im, _, _ = text_sprite(it["value"], it.get("font", "serif"), it.get("size", 220), (0, 0, 0))
        w, h = im.width / K, im.height / K
        if it.get("label"):
            l, _, _ = text_sprite(it["label"], it.get("label_font", "sans"), it.get("label_size", 52), (0, 0, 0), 860)
            w, h = max(w, l.width / K), h + l.height / K + 10
        return w, h, 0, (h - im.height / K) / 2
    if T == "pin" or T in ("circle", "arrow", "underline", "string", "scribble", "cross"):
        return None
    sp = st.sprite(it)
    if sp is None:
        return None
    w, h = sp.wh
    if T == "date" and getattr(sp, "lab", None):
        return w + st.sprites[sp.lab].wh[0] * 2 + 28, h, 0, 0
    return w, h, 0, 0


# ======================================================================= commands
def check(st, R):
    tl = st.tl
    print(f"look={st.look}  duration={tl.end:.2f}s  words={'estimated' if tl.estimated else 'heard'}  shots={len(st.d['shots'])}")
    events = []
    for s in st.d["shots"]:
        print(f"\n[{s['id']}] {s['_t0']:6.2f}-{s['_t1']:6.2f}s  out={s.get('out', 'slide')}")
        evs = [s["_t0"]] + [c["_t"] for c in s["_cam"][1:-1]]
        placed = []
        for it in s.get("items", []):
            print(f"   {it['_t']:6.2f}  {it['type']:9} {it['id']:12} at={it.get('at', '')!s:14} {it.get('text', it.get('src', it.get('value', it.get('big', ''))))!s:.40}")
            evs.append(it["_t"])
            for x in it.get("_hl_at", []):
                evs.append(x)
            sz = item_size(st, it)
            if sz and it["type"] not in ("tape", "splat"):
                tm = min(s["_t1"] - 0.05, it["_t"] + 0.6)
                cam = R.cam(s, tm)
                cx, cy = it.get("x", 540), it.get("y", 960) + sz[3]
                p, zf = R.world_to_screen((cx, cy), cam, it.get("d", 1.0))
                w, h = sz[0] * zf, sz[1] * zf
                box = (p[0] - w / 2, p[1] - h / 2, p[0] + w / 2, p[1] + h / 2)
                wb = (cx - sz[0] / 2, cy - sz[1] / 2, cx + sz[0] / 2, cy + sz[1] / 2)
                print(f"            world box x {wb[0]:.0f}-{wb[2]:.0f}  y {wb[1]:.0f}-{wb[3]:.0f}   screen y {box[1]:.0f}-{box[3]:.0f}")
                txt = it["type"] in ("title", "tag", "quote", "number", "date")
                if txt and (box[0] < SAFE[0] - 5 or box[2] > SAFE[2] + 5 or box[1] < SAFE[1] - 5 or box[3] > SAFE[3] + 5):
                    st.warn.append(f"{it['id']}: text item outside the Shorts safe area at {tm:.1f}s (box {[int(v) for v in box]})")
                if txt and st.d.get("subs", "low") == "low" and box[3] > SUB_Y - 40 and box[1] < SUB_Y + 40:
                    st.warn.append(f"{it['id']}: sits on the subtitle band (y {SUB_Y}) - move it up")
                if txt:
                    for oid, ob in placed:  # compared on the board (world space): camera moves don't fake overlaps
                        ix = min(wb[2], ob[2]) - max(wb[0], ob[0]); iy = min(wb[3], ob[3]) - max(wb[1], ob[1])
                        if ix > 12 and iy > 12 and not it.get("overlap_ok"):
                            st.warn.append(f"{it['id']} overlaps text {oid} ({ix:.0f}x{iy:.0f}px) - move one of them")
                    placed.append((it["id"], wb))
        evs = sorted(evs + [s["_t1"]])
        gaps = [(b - a, a) for a, b in zip(evs, evs[1:])]
        g = max(gaps) if gaps else (0, 0)
        if g[0] > 3.2:
            st.warn.append(f"{s['id']}: {g[0]:.1f}s with nothing new from {g[1]:.1f}s - add a beat (constant motion rule)")
        events += evs
    if st.renamed:
        print(f"\nnote: ids used in more than one shot were scoped per shot ({', '.join(st.renamed)})")
    print("\nWARNINGS:" if st.warn else "\nno warnings")
    for w in dict.fromkeys(st.warn):
        print("  -", w)


def cues(st):
    S = {"drop": "foley-paper-touch", "slide-u": "foley-paper-slide", "slide-l": "foley-paper-slide", "slide-r": "foley-paper-slide",
         "slide-d": "foley-paper-slide", "slide": "foley-paper-slide", "pop": "pop-small-in", "slam": "impact-medium-soft",
         "wipe": "swish-soft", "type": "keyboard-typing-quick-short", "fade": None}
    D = {"circle": "writing-marker-draw", "arrow": "writing-marker-draw", "underline": "writing-highlighter", "string": "foley-fabric-slide",
         "scribble": "writing-scribble", "cross": "writing-marker-tick"}
    out = []
    for k, s in enumerate(st.d["shots"]):
        for it in s.get("items", []):
            en = it.get("enter", default_enter(it, st.look))
            sid = D.get(it["type"]) or S.get(en)
            if it["type"] == "number":
                out.append(dict(id="data-countup-short", t=it["_t"], gain=0.22))
            if it["type"] == "tape":
                sid = "props-tape"
            if it["type"] == "pin":
                sid = "click-snap-soft"
            if sid and it.get("sfx", True):
                out.append(dict(id=it.get("sfx_id", sid), t=round(it["_t"] + 0.05, 3), gain=it.get("sfx_gain", 0.28)))
            for x in it.get("_hl_at", []) or ([] if not getattr(st.sprite(it), "hl", None) else [it["_t"] + 0.45]):
                out.append(dict(id="writing-highlighter", t=round(x + 0.05, 3), gain=0.22))
        if k + 1 < len(st.d["shots"]):
            kind = s.get("out", "slide")
            tid = {"slide": "whoosh-fast-soft", "slide-up": "whoosh-fast-soft", "zoom": "whoosh-medium-medium", "whip": "swish-medium",
                   "flash": "cinematic-hit-big", "match": "click-snap-soft", "cut": None}.get(kind)
            if tid == "cinematic-hit-big":
                tid = "boom-hit-soft"
            if tid:
                out.append(dict(id=tid, t=round(s["_t1"], 3), gain=0.3))
    out.sort(key=lambda c: c["t"])
    ded = []
    for c in out:
        if ded and c["t"] - ded[-1]["t"] < 0.12:
            continue
        ded.append(c)
    f = st.proj / "audio" / "cues.json"; f.parent.mkdir(exist_ok=True)
    json.dump(ded, open(f, "w"), indent=0)
    print(f, len(ded), "cues")


def styleframes(st, R):
    ims = []
    for s in st.d["shots"]:
        last = max([s["_t0"] + 0.2] + [it["_t"] + 0.6 for it in s.get("items", [])] + [max(it.get("_hl_at", [0])) + 0.6 for it in s.get("items", [])])
        t = min(s["_t1"] - 0.25, last)
        im = R.frame(t)
        ims.append(cv2.resize(im, (W // 3, H // 3), interpolation=cv2.INTER_AREA))
        cv2.putText(ims[-1], f"{s['id']} {t:.1f}s", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 215, 255), 2, cv2.LINE_AA)
    cols = 4
    rows = (len(ims) + cols - 1) // cols
    sheet = np.full((rows * (H // 3 + 8), cols * (W // 3 + 8), 3), 20, np.uint8)
    for i, im in enumerate(ims):
        y, x = (i // cols) * (H // 3 + 8), (i % cols) * (W // 3 + 8)
        sheet[y:y + H // 3, x:x + W // 3] = im
    cv2.imwrite(str(st.proj / "styleframes.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(st.proj / "styleframes.jpg")


def thumbnail(st, R, text, t):
    """Shorts cover: the chosen frame dimmed and softened, big serif headline, Vox-yellow rule under it."""
    img = R.frame(t, subs=False)
    img = cv2.GaussianBlur(img, (0, 0), 4)
    img = cv2.addWeighted(img, 0.42, np.zeros_like(img), 0.58, 0)
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    arr = np.ndarray((H, W, 4), np.uint8, sf.get_data()); arr[..., :3] = img; arr[..., 3] = 255; sf.mark_dirty()
    ctx = cairo.Context(sf)
    im, boxes, f = text_sprite(text.upper(), "serif", 132, (250, 248, 240), 900, spacing=1.0)
    lab = Sprite(im, K, shadow=True)
    y = 880
    ctx.save(); ctx.translate(C[0], y); ctx.scale(1 / K, 1 / K)
    ctx.set_source_surface(lab.sh, -im.width / 2 + 10, -im.height / 2 + 14); ctx.paint_with_alpha(0.7)
    ctx.set_source_surface(lab.s, -im.width / 2, -im.height / 2); ctx.paint()
    ctx.restore()
    ctx.set_source_rgb(*(c / 255 for c in st.accent))
    ctx.rectangle(C[0] - 180, y + im.height / K / 2 + 30, 360, 16); ctx.fill()
    sf.flush()
    cv2.imwrite(str(st.proj / "thumbnail.jpg"), arr[..., :3], [cv2.IMWRITE_JPEG_QUALITY, 92])
    print(st.proj / "thumbnail.jpg")


def render_range(proj, a, b, out):
    st = Story(proj); R = Renderer(st)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", str(out)], stdin=subprocess.PIPE)
    for f in range(a, b):
        p.stdin.write(R.frame(f / FPS).tobytes())
    p.stdin.close(); p.wait()


def render(proj, workers):
    from multiprocessing import Process
    st = Story(proj)
    n = int(st.tl.end * FPS)
    seg = proj / "segs"; seg.mkdir(exist_ok=True)
    cuts = [round(n * i / workers) for i in range(workers + 1)]
    ps = [Process(target=render_range, args=(proj, cuts[i], cuts[i + 1], seg / f"{i}.mp4")) for i in range(workers)]
    [q.start() for q in ps]; [q.join() for q in ps]
    (seg / "list.txt").write_text("".join(f"file '{i}.mp4'\n" for i in range(workers)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(seg / "list.txt"), "-c", "copy", str(proj / "clean.mp4")], check=True)
    mix = proj / "audio" / "mix.wav"
    if mix.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(proj / "clean.mp4"), "-i", str(mix), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-shortest", "-movflags", "+faststart", str(proj / "final.mp4")], check=True)
    for f in seg.iterdir():
        f.unlink()
    seg.rmdir()
    print(proj / ("final.mp4" if mix.exists() else "clean.mp4"), f"{n / FPS:.1f}s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("proj")
    ap.add_argument("--check", action="store_true"); ap.add_argument("--frames", action="store_true")
    ap.add_argument("--still", type=float); ap.add_argument("--cues", action="store_true")
    ap.add_argument("--thumb"); ap.add_argument("--thumb-t", type=float)
    ap.add_argument("--workers", type=int, default=max(1, min(4, (os.cpu_count() or 2))))
    a = ap.parse_args()
    proj = Path(a.proj).resolve()
    if not any([a.check, a.frames, a.still is not None, a.cues, a.thumb]):
        return render(proj, a.workers)
    st = Story(proj); R = Renderer(st)
    if a.check: check(st, R)
    if a.cues: cues(st)
    if a.frames: styleframes(st, R)
    if a.still is not None:
        cv2.imwrite(str(proj / "still.png"), R.frame(a.still)); print(proj / "still.png")
    if a.thumb:
        thumbnail(st, R, a.thumb, a.thumb_t if a.thumb_t is not None else st.d["shots"][0]["_t1"] - 0.3)


if __name__ == "__main__":
    main()
