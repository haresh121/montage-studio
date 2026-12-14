#!/usr/bin/env python3
"""Caption engine: 8 signature styles + smart free-space placement for 9:16 Shorts.

Styles (ids):  punch (1 Bold Pop, extruded)   wipe (2 Karaoke, colour wipes through each word)
               slide (3 Box, springy box)      terminal (4 Typewriter)   sticker (6 Toy Sticker)
               ring (7 Lens Ring, orbits a round subject)   focus (8 Focus Band, racks focus)
               stack (9 Keyword Stack, keyword slams)
Script keywords: wrap a word in *asterisks* in script.txt to make it the keyword / accent word.

Use from an engine:
    from captions import Captioner
    cap = Captioner(words_json, style="punch", W=1080, H=1920, accent=(255,214,0))
    cap.plan(subject_at, proxy_at)       # subject_at(t)->list of boxes [x0,y0,x1,y1]; proxy_at(t)->small RGB frame or None
    cap.save("captions_plan.json")        # or Captioner.load(...) in render workers
    frame = cap.draw(frame_uint8_rgb, t, ring=(cx, cy, r) or None)
Dialogue: pass lines= (lines.json) and draw(..., anchors={"MIA": (x, y)}) - lines with a speaker become speech
bubbles pointing at that character's head; narration keeps the chosen style.
Placement: never inside the Shorts UI (top 288 px, bottom 422 px, right 130 px, left 65 px), never on a subject box,
prefers calm areas, and keeps the same spot between chunks unless it has to move.
"""
import json, math, re
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONTS = Path(__file__).resolve().parents[2] / "fonts"
SAFE = (65, 288, 950, 1498)
_fc = {}

def font(name, size, wght=None):
    k = (name, int(size), wght)
    if k not in _fc:
        f = ImageFont.truetype(str(FONTS / name), int(size))
        if wght: f.set_variation_by_axes([wght] if name != "Fredoka.ttf" else [wght, 100])
        _fc[k] = f
    return _fc[k]

def ease_out_back(x, k=1.9):
    x = min(max(x, 0), 1); return 1 + (k + 1) * (x - 1) ** 3 + k * (x - 1) ** 2
def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def tsize(f, s):
    b = f.getbbox(s); return b[2] - b[0], b[3] - b[1]

def load_words(path):
    out = []
    for w in json.load(open(path)):
        raw = w["w"]; emph = "*" in raw
        out.append({"w": raw.replace("*", ""), "s": w["s"], "e": w["e"], "line": w["line"], "emph": emph})
    return out

# ---------------------------------------------------------------- styles
class Style:
    max_words = 3; pref_y = 1300; scrim = True
    def words(self, ch): return ch["words"]
    def size(self, ch): raise NotImplementedError
    def render(self, ch, t, acc): raise NotImplementedError

def word_state(w, t):
    return "wait" if t < w["s"] else ("now" if t < w["e"] else "done")

class Punch(Style):
    """1 Bold Pop: uppercase heavy type with a hard extruded shadow; each word punches in; active word accent."""
    max_words = 3; pref_y = 1310
    def lines(self, ch):
        ws = [w["w"].upper() for w in ch["words"]]; f = font("Montserrat.ttf", 104, 900)
        wid = lambda l: sum(tsize(f, w)[0] for w in l) + 28 * (len(l) - 1)
        if wid(ws) <= 820 or len(ws) == 1: return [ws]
        best = min(range(1, len(ws)), key=lambda k: max(wid(ws[:k]), wid(ws[k:])))  # most balanced 2-line split
        return [ws[:best], ws[best:]]
    def fsize(self, ch):
        f = 104; ls = self.lines(ch)
        while f > 60 and max(sum(tsize(font("Montserrat.ttf", f, 900), w)[0] for w in l) + 28 * (len(l) - 1) for l in ls) > 820: f -= 6
        return f
    def size(self, ch): f = self.fsize(ch); return 880, int(len(self.lines(ch)) * f * 1.12 + 40)
    def render(self, ch, t, acc):
        f = font("Montserrat.ttf", self.fsize(ch), 900); W, H = self.size(ch); im = Image.new("RGBA", (W, H)); idx = 0
        lh = f.size * 1.12; y = 20 + lh * 0.82
        for l in self.lines(ch):
            ws = [tsize(f, w)[0] for w in l]; x = (W - sum(ws) - 28 * (len(l) - 1)) / 2
            for w, wd in zip(l, ws):
                src = ch["words"][idx]; idx += 1; st = word_state(src, t)
                if st != "wait":
                    p = (t - src["s"]) / 0.14; sc = 0.55 + 0.45 * ease_out_back(p); ang = ((hash(src["w"]) % 7) - 3) * 0.8 * (1 - ease_out(p * 0.7))
                    fill = acc if (st == "now" or src["emph"]) else (255, 255, 255)
                    g = Image.new("RGBA", (int(wd + 60), int(f.size * 1.6))); d = ImageDraw.Draw(g); gx, gy = 30, f.size * 1.15
                    for k in range(7, 0, -1): d.text((gx, gy + k * 2), w, font=f, fill=(25, 22, 40, 255), anchor="ls", stroke_width=7, stroke_fill=(25, 22, 40, 255))
                    d.text((gx, gy), w, font=f, fill=fill, anchor="ls", stroke_width=7, stroke_fill=(15, 12, 25, 255))
                    g = g.resize((max(1, int(g.width * sc)), max(1, int(g.height * sc))), Image.BICUBIC).rotate(ang, Image.BICUBIC, expand=True)
                    im.alpha_composite(g, (int(x + wd / 2 - g.width / 2), int(y - f.size * 0.5 - g.height / 2)))
                x += wd + 28
            y += lh
        return im

class Wipe(Style):
    """2 Karaoke Glow: the whole phrase waits dim; colour wipes through each word as it is spoken, with a glow."""
    max_words = 7; pref_y = 430
    def lines(self, ch):
        ws = [w["w"] for w in ch["words"]]; f = font("Montserrat.ttf", 76, 800)
        if sum(tsize(f, w)[0] for w in ws) + 22 * len(ws) < 820: return [list(range(len(ws)))]
        k = math.ceil(len(ws) / 2); return [list(range(k)), list(range(k, len(ws)))]
    def size(self, ch): return 900, 60 + 100 * len(self.lines(ch))
    def render(self, ch, t, acc):
        f = font("Montserrat.ttf", 76, 800); W, H = self.size(ch); base = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(base)
        glow = Image.new("RGBA", (W, H)); gd = ImageDraw.Draw(glow); fill_l = Image.new("RGBA", (W, H)); fd = ImageDraw.Draw(fill_l)
        y = 100
        for l in self.lines(ch):
            ws = [tsize(f, ch["words"][i]["w"])[0] for i in l]; x = (W - sum(ws) - 22 * (len(l) - 1)) / 2
            for i, wd in zip(l, ws):
                w = ch["words"][i]; st = word_state(w, t); txt = w["w"]
                d.text((x + 3, y + 4), txt, font=f, fill=(0, 0, 0, 150), anchor="ls")
                d.text((x, y), txt, font=f, fill=(255, 255, 255, 255 if st == "done" else 110), anchor="ls")
                if st == "now" or (st == "done" and w["emph"]):
                    p = 1 if st == "done" else ease_out((t - w["s"]) / max(w["e"] - w["s"], 0.05))
                    tmp = Image.new("RGBA", (W, H)); ImageDraw.Draw(tmp).text((x, y), txt, font=f, fill=acc + (255,), anchor="ls")
                    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle((x - 4, 0, x + (wd + 8) * p, H), fill=255)
                    fill_l.paste(tmp, (0, 0), Image.composite(tmp, Image.new("RGBA", (W, H)), m).split()[3])
                    if st == "now": gd.text((x, y), txt, font=f, fill=acc + (255,), anchor="ls", stroke_width=4, stroke_fill=acc + (255,))
                x += wd + 22
            y += 100
        g = glow.filter(ImageFilter.GaussianBlur(16)); out = Image.alpha_composite(Image.alpha_composite(g, g), base)
        return Image.alpha_composite(out, fill_l)

class Slide(Style):
    """3 Box Highlight: uppercase words; a colour box springs from word to word, stretching as it travels."""
    max_words = 3; pref_y = 420; PAL = [(255, 64, 129), (0, 170, 255), (255, 150, 0), (124, 77, 255)]
    def fsize(self, ch):
        s = 84
        while s > 54 and sum(tsize(font("ArchivoBlack-Regular.ttf", s), w["w"].upper())[0] for w in ch["words"]) + 34 * len(ch["words"]) > 830: s -= 4
        return s
    def size(self, ch): return 900, 170
    def render(self, ch, t, acc):
        f = font("ArchivoBlack-Regular.ttf", self.fsize(ch)); W, H = self.size(ch); im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im)
        ws = [w["w"].upper() for w in ch["words"]]; wd = [tsize(f, w)[0] for w in ws]; x = (W - sum(wd) - 34 * (len(ws) - 1)) / 2; xs = []
        for w in wd: xs.append(x); x += w + 34
        col = self.PAL[ch["i"] % 4]; cy = 112
        cur = max([i for i, w in enumerate(ch["words"]) if t >= w["s"]] or [0]); prev = max(cur - 1, 0)
        p = ease_out_back((t - ch["words"][cur]["s"]) / 0.16, 1.2) if cur > 0 else 1
        x0 = xs[prev] + (xs[cur] - xs[prev]) * p; x1 = xs[prev] + wd[prev] + (xs[cur] + wd[cur] - xs[prev] - wd[prev]) * p
        stretch = 1 - 0.12 * math.sin(min(max(p, 0), 1) * math.pi)
        hh = f.size * 0.72 * stretch
        if t >= ch["words"][0]["s"]: d.rounded_rectangle((x0 - 16, cy - f.size * 0.86 - (hh - f.size * 0.72), x1 + 16, cy + 18), 16, fill=col + (255,))
        for i, (w, xx) in enumerate(zip(ws, xs)):
            on = (i == cur and t >= ch["words"][0]["s"])
            d.text((xx, cy), w, font=f, fill=(255, 255, 255, 255), anchor="ls", stroke_width=0 if on else 7, stroke_fill=(10, 10, 20, 255))
        return im

class Terminal(Style):
    """4 Typewriter: monospace letters type at the speaking rate, block cursor, dark strip with faint scanlines."""
    max_words = 6; pref_y = 400; color = (170, 255, 170)
    def lines(self, ch):
        ws = [w["w"] for w in ch["words"]]; out = [[]]; n = 2
        for i, w in enumerate(ws):
            if sum(len(ws[j]) + 1 for j in out[-1]) + len(w) > 22: out.append([])
            out[-1].append(i)
        return out
    def size(self, ch): return 860, 60 + 76 * len(self.lines(ch))
    def render(self, ch, t, acc):
        f = font("SpaceMono-Bold.ttf", 56); W, H = self.size(ch); im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im)
        a = min(1, (t - ch["s"] + 0.1) / 0.15)
        d.rectangle((0, 0, W, H), fill=(8, 12, 10, int(200 * a)))
        for yy in range(0, H, 4): d.line((0, yy, W, yy), fill=(255, 255, 255, 10))
        y = 70; cx, cyy = 40, 70
        for li, l in enumerate(self.lines(ch)):
            if li and t < ch["words"][l[0]]["s"]: break
            s = "> "; d.text((30, y), s, font=f, fill=self.color + (int(140 * a),), anchor="ls"); x = 30 + tsize(f, "> ")[0] + 12
            for i in l:
                w = ch["words"][i]; n = len(w["w"])
                k = n if t >= w["e"] else (0 if t < w["s"] else int(n * (t - w["s"]) / max(w["e"] - w["s"], 0.05)) + 1)
                txt = w["w"][:k]
                d.text((x, y), txt, font=f, fill=(255, 220, 120) if w["emph"] else self.color, anchor="ls")
                if k: cx, cyy = x + tsize(f, txt + "_")[0] - tsize(f, "_")[0] + 6, y
                x += tsize(f, w["w"] + " ")[0] + 4 if k == n else tsize(f, txt)[0]
                if k < n: break
            y += 76
        typing = any(w["s"] <= t < w["e"] for w in ch["words"])
        if typing or int(t * 2.4) % 2 == 0: d.rectangle((cx, cyy - 46, cx + 28, cyy + 6), fill=self.color)
        return im

class Sticker(Style):
    """6 Toy Sticker: the phrase is printed on a die-cut sticker that slaps on, tilted; spoken word turns accent."""
    max_words = 3; pref_y = 440; scrim = False
    def size(self, ch): return 960, 260
    def render(self, ch, t, acc):
        f = font("Fredoka.ttf", 86, 700); W, H = self.size(ch); txt = " ".join(w["w"] for w in ch["words"])
        while tsize(f, txt)[0] > 660 and f.size > 50: f = font("Fredoka.ttf", f.size - 6, 700)
        tw = tsize(f, txt)[0]; s = Image.new("RGBA", (int(tw + 120), int(f.size * 1.9))); d = ImageDraw.Draw(s)
        bg = (255, 255, 255) if ch["i"] % 2 == 0 else (255, 214, 0)
        d.rounded_rectangle((8, 8, s.width - 8, s.height - 8), int(f.size * 0.55), fill=bg + (255,), outline=(255, 255, 255, 255), width=9)
        d.polygon([(s.width - 60, 8), (s.width - 8, 8), (s.width - 8, 60)], fill=(225, 225, 225, 255) if ch["i"] % 2 == 0 else (235, 190, 0, 255))
        x = 60
        for w in ch["words"]:
            st = word_state(w, t); col = acc if st == "now" else ((220, 60, 40) if w["emph"] else (30, 30, 42))
            d.text((x, s.height / 2), w["w"], font=f, fill=col + (255,), anchor="lm"); x += tsize(f, w["w"] + " ")[0] + 4
        p = (t - ch["s"]) / 0.22; sc = 1.15 - 0.15 * ease_out_back(p, 2.4); ang = (-4 if ch["i"] % 2 == 0 else 4) * (1 + 2.5 * (1 - ease_out(p)))
        s = s.resize((int(s.width * sc), int(s.height * sc)), Image.BICUBIC).rotate(ang, Image.BICUBIC, expand=True)
        sh = Image.new("RGBA", s.size, (0, 0, 0, 0)); sh.putalpha(s.split()[3].point(lambda v: int(v * 0.45))); sh = sh.filter(ImageFilter.GaussianBlur(9))
        im = Image.new("RGBA", (W, H)); ox, oy = (W - s.width) // 2, (H - s.height) // 2
        im.alpha_composite(sh, (max(0, ox + 8), max(0, oy + 16))); im.alpha_composite(s, (max(0, ox), max(0, oy))); return im

class Focus(Style):
    """8 Focus Band: quiet serif italic lead-in + spaced caps keyword line; racks from blur to sharp; underline grows."""
    max_words = 6; pref_y = 440
    def split(self, ch):
        ws = ch["words"]; em = [i for i, w in enumerate(ws) if w["emph"]]
        k = em[0] if em else max(len(ws) - 2, 0)
        if len(ws) <= 2: k = 0
        return ws[:k], ws[k:]
    def size(self, ch): return 920, 230
    def render(self, ch, t, acc):
        lead, main = self.split(ch); W, H = self.size(ch); im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im)
        fi = font("DMSerifDisplay-Italic.ttf", 66); fb = font("Montserrat.ttf", 84, 800)
        mt = " ".join(w["w"].upper() for w in main)
        while tsize(fb, mt)[0] > 800 and fb.size > 50: fb = font("Montserrat.ttf", fb.size - 6, 800)
        p = ease_out((t - ch["s"]) / 0.3)
        lt = " ".join(w["w"] for w in lead)
        for o, col in ((4, (0, 0, 0, 150)), (0, (255, 255, 255, 255))):
            sw = 0 if o else 3
            if lt: d.text((W / 2 + o, 72 + o), lt, font=fi, fill=col, anchor="ms", stroke_width=sw, stroke_fill=(20, 18, 30, 140))
            if t >= main[0]["s"] - 0.05 or not lt: d.text((W / 2 + o, 170 + o), mt, font=fb, fill=col if o else (255, 255, 255, 255), anchor="ms", stroke_width=sw, stroke_fill=(20, 18, 30, 150))
        if t >= main[0]["s"]:
            q = ease_out((t - main[0]["s"]) / 0.5); mw = tsize(fb, mt)[0]
            d.line((W / 2 - mw / 2 * q, 196, W / 2 + mw / 2 * q, 196), fill=acc + (255,), width=6)
        if p < 1: im = im.filter(ImageFilter.GaussianBlur(float(10 * (1 - p))))
        return im

class Stack(Style):
    """9 Keyword Stack: small lead-in builds word by word, then the keyword slams in huge."""
    max_words = 5; pref_y = 1330
    def key(self, ch):
        ws = ch["words"]; em = [i for i, w in enumerate(ws) if w["emph"]]
        if em: return em[-1]
        tail = list(range(max(0, len(ws) - 3), len(ws))); return max(tail, key=lambda i: len(re.sub(r"\W", "", ws[i]["w"])))
    def size(self, ch): return 900, 330
    def render(self, ch, t, acc):
        W, H = self.size(ch); im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im); k = self.key(ch)
        fs = font("Montserrat.ttf", 56, 800); lead = [w for i, w in enumerate(ch["words"]) if i != k]
        txt = " ".join(w["w"] for w in lead if t >= w["s"] - 0.02)
        if txt: d.text((W / 2, 80), txt.lower(), font=fs, fill="white", anchor="ms", stroke_width=6, stroke_fill="black")
        kw = re.sub(r"[^\w']", "", ch["words"][k]["w"]).upper(); fk = font("Anton-Regular.ttf", 210)
        while tsize(fk, kw)[0] > 840 and fk.size > 80: fk = font("Anton-Regular.ttf", fk.size - 10)
        if t >= ch["words"][k]["s"]:
            p = (t - ch["words"][k]["s"]) / 0.15; sc = 1.7 - 0.7 * ease_out_back(p, 1.4)
            g = Image.new("RGBA", (W, 260)); ImageDraw.Draw(g).text((W / 2, 230), kw, font=fk, fill=acc + (255,), anchor="ms", stroke_width=11, stroke_fill="black")
            g = g.resize((int(W * sc), int(260 * sc)), Image.BICUBIC)
            im.alpha_composite(g.crop((max(0, (g.width - W) // 2), max(0, (g.height - 260) // 2), max(0, (g.width - W) // 2) + W, max(0, (g.height - 260) // 2) + 260)) if sc > 1 else g,
                               (max(0, (W - g.width) // 2), 70 + max(0, (260 - g.height) // 2)))
        return im

class Ring(Style):
    """7 Lens Ring: words curve along a circle around a round subject (a portal, lens, planet). Needs ring=(cx,cy,r)."""
    max_words = 4; scrim = False
    def size(self, ch): return 0, 0
    def draw_ring(self, layer, ch, t, acc, ring):
        cx, cy, r = ring; R = r + 70; fs = 70
        txt0 = "  ".join(w["w"].upper() for w in ch["words"])
        while fs > 40 and (sum(tsize(font("Montserrat.ttf", fs, 900), ch_)[0] if ch_ != " " else fs / 4 for ch_ in txt0) + 3 * len(txt0)) / (R + 10) > 3.5: fs -= 4
        f = font("Montserrat.ttf", fs, 900); R = r + fs + 4
        shown = [w for w in ch["words"] if t >= w["s"] - 0.02]
        if not shown: return
        txt = "  ".join(w["w"].upper() for w in ch["words"]); widths = [tsize(f, c)[0] if c != " " else fs / 4 for c in txt]
        total = sum(widths) + 3 * len(txt); spin = (t - ch["s"]) * 0.06
        a = -math.pi / 2 - total / R / 2 + spin; pos = 0; wi = 0; ci = 0
        bounds = []
        for wi, w in enumerate(ch["words"]):
            word = w["w"].upper(); vis = t >= w["s"] - 0.02; st = word_state(w, t)
            for c in word:
                cw = tsize(f, c)[0] + 3; ang = a + (cw / 2) / R
                if vis:
                    p = ease_out((t - w["s"]) / 0.18); rr = R + 40 * (1 - p)
                    g = Image.new("RGBA", (150, 150)); ImageDraw.Draw(g).text((75, 75), c, font=f, fill=(acc if st == "now" or w["emph"] else (255, 255, 255)) + (int(255 * p),), anchor="mm", stroke_width=8, stroke_fill=(10, 10, 20, int(255 * p)))
                    g = g.rotate(-math.degrees(ang + math.pi / 2), Image.BICUBIC)
                    layer.alpha_composite(g, (int(cx + rr * math.cos(ang) - 75), int(cy + rr * math.sin(ang) - 75)))
                a += cw / R
            a += (2 * fs / 4 + 6) / R

def speaker_color(name):
    pal = [(232, 76, 61), (46, 134, 222), (39, 174, 96), (243, 156, 18), (142, 68, 173), (22, 160, 133)]
    return pal[sum(map(ord, name)) % len(pal)]

def bubble(ch, t, anchor, W=1080, H=1920):
    """Speech bubble for a character line: rounded white bubble, speaker-coloured outline and name tab,
    words pop in as spoken, tail pointing at the anchor (above the speaker's head). Stays in the safe area."""
    f = font("Fredoka.ttf", 62, 600); fn = font("Montserrat.ttf", 30, 800); col = speaker_color(ch["speaker"])
    ws = ch["words"]; lines, cur = [], []
    for w in ws:
        if cur and sum(tsize(f, x["w"] + " ")[0] for x in cur + [w]) > 700: lines.append(cur); cur = []
        cur.append(w)
    lines.append(cur)
    bw = int(max(sum(tsize(f, x["w"] + " ")[0] for x in l) for l in lines)) + 70; bh = 78 * len(lines) + 54
    ax, ay = anchor; x0 = int(min(max(ax - bw / 2, SAFE[0]), SAFE[2] - bw)); y1 = int(ay - 46); y0 = y1 - bh
    below = y0 < SAFE[1]
    if below: y0 = int(ay + 60); y1 = y0 + bh  # no room above the head: hang the bubble below the anchor
    p = ease_out_back((t - ch["s"] + 0.04) / 0.16, 1.6); sc = 0.6 + 0.4 * p
    lay = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(lay)
    tx = min(max(ax, x0 + 50), x0 + bw - 50)
    tail = [(tx - 26, y1 - 4), (tx + 26, y1 - 4), (ax, ay - 8)] if not below else [(tx - 26, y0 + 4), (tx + 26, y0 + 4), (ax, ay + 8)]
    sh = Image.new("RGBA", (W, H)); sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle((x0 + 6, y0 + 10, x0 + bw + 6, y1 + 10), 38, fill=(0, 0, 0, 90)); sd.polygon([(a + 6, b + 10) for a, b in tail], fill=(0, 0, 0, 90))
    d.polygon(tail, fill=col + (255,)); d.rounded_rectangle((x0 - 5, y0 - 5, x0 + bw + 5, y1 + 5), 42, fill=col + (255,))
    inner = [(tx - 17, y1 - 8), (tx + 17, y1 - 8), (ax + (0 if not below else 0), ay - 20)] if not below else [(tx - 17, y0 + 8), (tx + 17, y0 + 8), (ax, ay + 20)]
    d.rounded_rectangle((x0, y0, x0 + bw, y1), 38, fill=(255, 255, 255, 255)); d.polygon(inner, fill=(255, 255, 255, 255))
    name = ch["speaker"].title(); nw = tsize(fn, name)[0] + 34
    d.rounded_rectangle((x0 + 26, y0 - 26, x0 + 26 + nw, y0 + 16), 14, fill=col + (255,)); d.text((x0 + 26 + nw / 2, y0 - 5), name, font=fn, fill="white", anchor="mm")
    y = y0 + 34 + 60
    for l in lines:
        x = x0 + 35
        for w in l:
            st = word_state(w, t)
            if st != "wait":
                k = ease_out_back((t - w["s"]) / 0.12, 1.5); g = Image.new("RGBA", (int(tsize(f, w["w"])[0] + 20), 100))
                ImageDraw.Draw(g).text((10, 80), w["w"], font=f, fill=(col if (st == "now" or w["emph"]) else (34, 30, 44)) + (255,), anchor="ls")
                g = g.resize((max(1, int(g.width * (0.7 + 0.3 * k))), max(1, int(g.height * (0.7 + 0.3 * k)))), Image.BICUBIC)
                lay.alpha_composite(g, (int(x - 10 + (1 - (0.7 + 0.3 * k)) * g.width * 0.2), int(y - 80 * (0.7 + 0.3 * k))))
            x += tsize(f, w["w"] + " ")[0] + 4
        y += 78
    if sc < 0.999:  # pop the whole bubble in from its tail
        lay = lay.resize((int(W * sc), int(H * sc)), Image.BICUBIC); full = Image.new("RGBA", (W, H))
        full.alpha_composite(lay, (int(ax - ax * sc), int(ay - ay * sc))); lay = full
    return Image.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)), lay)

STYLES = {"punch": Punch, "wipe": Wipe, "slide": Slide, "terminal": Terminal, "sticker": Sticker, "ring": Ring, "focus": Focus, "stack": Stack}
NUM = {"1": "punch", "2": "wipe", "3": "slide", "4": "terminal", "6": "sticker", "7": "ring", "8": "focus", "9": "stack"}

def suggest(topic_mood):
    """Rough default; the SKILL tells the agent to reason about it, this is the fallback."""
    m = topic_mood.lower()
    for keys, s in ((("mystery", "secret", "hidden", "code", "hack", "data"), "terminal"), (("toy", "cute", "tiny", "kids", "food"), "sticker"),
                    (("calm", "beautiful", "nature", "history"), "focus"), (("fact", "number", "biggest", "money"), "stack"),
                    (("portal", "planet", "eye", "lens", "space"), "ring"), (("story", "emotional"), "wipe")):
        if any(k in m for k in keys): return s
    return "punch"

# ---------------------------------------------------------------- chunking + placement
def chunk(words, style):
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= style.max_words or w["line"] != cur[-1]["line"] or w["s"] - cur[-1]["e"] > 0.45):
            out.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.!?]$", w["w"]) and len(cur) >= 2: out.append(cur); cur = []
    if cur: out.append(cur)
    # avoid 1-word orphans at line ends by merging back when it fits
    fixed = []
    for c in out:
        if fixed and len(c) == 1 and len(fixed[-1]) < style.max_words + 1 and c[0]["line"] == fixed[-1][-1]["line"]: fixed[-1] += c
        else: fixed.append(c)
    return [{"i": i, "words": c, "s": c[0]["s"], "e": c[-1]["e"]} for i, c in enumerate(fixed)]

def overlap(a, b):
    x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    return max(0, x1 - x0) * max(0, y1 - y0)

class Captioner:
    def __init__(self, words, style="punch", W=1080, H=1920, accent=(255, 214, 0), fallback="punch", lines=None):
        self.words = load_words(words) if isinstance(words, (str, Path)) else words
        self.style_id = NUM.get(str(style), style); self.st = STYLES[self.style_id](); self.W, self.H = W, H
        self.acc = tuple(accent); self.fb = STYLES[fallback](); self.chunks = chunk(self.words, self.st)
        spk = {}
        if lines is not None:
            L = json.load(open(lines))["lines"] if isinstance(lines, (str, Path)) else lines
            spk = {l["i"]: l.get("speaker") for l in L}
        for c in self.chunks: c["speaker"] = spk.get(c["words"][0]["line"])
        if self.style_id == "ring":  # ring chunks also get a fallback placement for when no round subject is on screen
            for c in self.chunks: c["fb"] = True

    def plan(self, subject_at, proxy_at=None, quiet_at=None):
        """Pick one spot per chunk. subject_at(t) -> boxes to keep clear; quiet_at(t) -> optional preferred y band (y0,y1)."""
        prev_y = None
        for c in self.chunks:
            st = self.fb if self.style_id == "ring" else self.st
            bw, bh = st.size(c); ts = np.linspace(c["s"], c["e"] + 0.2, 5)
            boxes = [b for t in ts for b in (subject_at(t) or [])]
            boxes = [(b[0] - 40, b[1] - 40, b[2] + 40, b[3] + 40) for b in boxes]
            prox = proxy_at(c["s"]) if proxy_at else None
            if prox is not None:
                g = np.abs(np.diff(prox.astype(np.float32).mean(2), axis=0))[:, :-1] + np.abs(np.diff(prox.astype(np.float32).mean(2), axis=1))[:-1]
                sy, sx = prox.shape[0] / self.H, prox.shape[1] / self.W
            band = quiet_at(c["s"]) if quiet_at else None
            cx = (SAFE[0] + SAFE[2]) / 2; best = None
            for y in range(int(SAFE[1] + bh / 2), int(SAFE[3] - bh / 2) + 1, 16):
                r = (cx - bw / 2, y - bh / 2, cx + bw / 2, y + bh / 2)
                ov = sum(overlap(r, b) for b in boxes) / (bw * bh)
                busy = 0; bright = 0
                if prox is not None:
                    reg = g[int(r[1] * sy):int(r[3] * sy), int(max(r[0], 0) * sx):int(min(r[2], self.W) * sx)]
                    busy = float(reg.mean()) / 40 if reg.size else 0
                    pr = prox[int(r[1] * sy):int(r[3] * sy), int(max(r[0], 0) * sx):int(min(r[2], self.W) * sx)]
                    bright = float(pr.mean()) / 255 if pr.size else 0
                pref = st.pref_y if not band else (band[0] + band[1]) / 2
                score = ov * 1000 + busy * 25 + abs(y - pref) / self.H * 12 + (6 if prev_y is not None and abs(y - prev_y) > 30 else 0)
                score += bright * 6  # white type prefers darker areas
                if best is None or score < best[0]: best = (score, y, ov, busy, bright)
            c["x"], c["y"] = cx, best[1]; c["covers"] = round(best[2], 3); c["busy"] = round(best[3], 3)
            c["scrim"] = st.scrim and (best[3] > 0.35 or best[4] > 0.6)  # soft dark backing on busy or bright areas
            prev_y = best[1]
        return self.chunks

    def save(self, path):
        json.dump({"style": self.style_id, "accent": self.acc, "chunks": self.chunks}, open(path, "w"))
    @classmethod
    def load(cls, path, W=1080, H=1920):
        d = json.load(open(path)); o = cls.__new__(cls); o.style_id = d["style"]; o.st = STYLES[o.style_id](); o.fb = Punch()
        o.acc = tuple(d["accent"]); o.chunks = d["chunks"]; o.W, o.H = W, H; return o

    def active(self, t):
        for k, c in enumerate(self.chunks):
            nxt = self.chunks[k + 1]["s"] if k + 1 < len(self.chunks) else c["e"] + 0.6
            if c["s"] - 0.04 <= t < min(nxt - 0.02, c["e"] + 0.6): return c
        return None

    def draw(self, frame, t, ring=None, anchors=None):
        """frame: HxWx3 uint8 RGB. ring: (cx, cy, r) of a round subject, used by the ring style when it fits.
        anchors: {speaker: (x, y)} screen points above each character's head, for speech bubbles."""
        t = float(t); c = self.active(t)
        if c is None: return frame
        img = Image.fromarray(frame).convert("RGBA")
        who = c.get("speaker")
        if who and anchors and who in anchors and anchors[who] is not None:
            ax, ay = anchors[who]
            if -50 < ax < self.W + 50 and 0 < ay < self.H:
                return np.asarray(Image.alpha_composite(img, bubble(c, t, (ax, ay), self.W, self.H)).convert("RGB"))
        if self.style_id == "ring" and ring and 120 < ring[2] < 330 and ring[1] - ring[2] - 150 > SAFE[1]:
            lay = Image.new("RGBA", img.size); self.st.draw_ring(lay, c, t, self.acc, ring)
            return np.asarray(Image.alpha_composite(img, lay).convert("RGB"))
        st = self.fb if self.style_id == "ring" else self.st
        blk = st.render(c, t, self.acc); x, y = int(c["x"] - blk.width / 2), int(c["y"] - blk.height / 2)
        if c.get("scrim"):
            sc = Image.new("RGBA", img.size); ImageDraw.Draw(sc).rounded_rectangle((x + 40, y + 20, x + blk.width - 40, y + blk.height - 20), 80, fill=(0, 0, 0, 120))
            img = Image.alpha_composite(img, sc.filter(ImageFilter.GaussianBlur(40)))
        img.alpha_composite(blk, (max(0, x), max(0, y)))
        return np.asarray(img.convert("RGB"))
