"""Scene blocks -> HTML + CSS + GSAP calls. Every block lands on a spoken word ("at") like Vox does.

Position fields are fractions of the frame: x, y = centre (0-1), w = width share (0-1). Sizes are px at 1080 short side.
Common: id, at, enter (fade|rise|drop|pop|slam|zoom|blur|wipe|wipe-u|slide-l|slide-r|slide-u|slide-d|none), dur,
exit_at, rot, z, class, style (extra CSS).
Types: title, text, kinetic, image, video, number, chart, map, quote, list, lowerthird, compare, callout, shape,
code, timeline, box.
"""
import html as H
import json, math, re

from .geo import Map, countries, bbox_of


def esc(s):
    return H.escape(str(s))


def emph(s, cls="em"):
    """*word* -> accent span."""
    return re.sub(r"\*([^*]+)\*", lambda m: f'<span class="{cls}">{m.group(1)}</span>', esc(s))


class Ctx:
    def __init__(self, P, scene, uid, js, css, assets):
        self.P, self.s, self.uid, self.js, self.css, self.assets = P, scene, uid, js, css, assets
        self.W, self.H = P.w, P.h
        self.U = min(P.w, P.h) / 1080

    def t(self, at, who):
        return self.P.when(at, self.s["_t0"], self.s["_t1"], who)

    def px(self, v):
        return f"{v * self.U:.1f}px"

    def box(self, b, wdef=0.8):
        x, y, w = b.get("x", 0.5), b.get("y", 0.5), b.get("w", wdef)
        st = f"left:{x * 100:.2f}%;top:{y * 100:.2f}%;width:{w * 100:.2f}%;transform:translate(-50%,-50%) rotate({b.get('rot', 0)}deg);"
        if "h" in b:
            st += f"height:{b['h'] * 100:.2f}%;"
        return st + f"z-index:{b.get('z', 5)};" + b.get("style", "")

    def anchor(self, name):
        """Screen track of a 3D point exported by the scene's renderer: {fps, t0, pts[[x, y], ...]} or None."""
        f = self.P.p("clips", f"{self.s['id']}.anchors.json")
        if not f.exists():
            return None
        j = json.loads(f.read_text())
        return dict(fps=j["fps"], t0=j["t0"], pts=j["names"][name]) if name in j["names"] else None

    def asset(self, name):
        if "." not in name.split("/")[-1]:  # bare name -> the file research/get saved (wreck -> wreck.jpg)
            hit = sorted(self.P.p("assets").glob(name + ".*"))
            hit = [h for h in hit if not h.name.endswith(".cut.png")] or hit
            name = hit[0].name if hit else name
        self.assets.add(name)
        return f"assets/{name}"

    def anim(self, sel, b, kind_default="rise", dur=None):
        t = self.t(b.get("at"), b["id"])
        self.js.append(f'S.enter(tl,"{sel}","{b.get("enter", kind_default)}",{t:.3f},{b.get("dur", dur or 0.45)});')
        if b.get("exit_at"):
            self.js.append(f'S.exit(tl,"{sel}",{self.t(b["exit_at"], b["id"]):.3f});')
        return t


# ------------------------------------------------------------------ blocks
def title(c, b):
    i = c.uid(b)
    font = b.get("font", "display")
    c.css.append(f"#{i}{{font-size:{c.px(b.get('size', 110))};}}")
    t = c.anim(f"#{i}", b, "wipe" if b.get("enter") is None else None, 0.6)
    return f'<div id="{i}" class="blk title f-{font} {b.get("class", "")}" style="{c.box(b, 0.86)}{"color:" + b["color"] + ";" if b.get("color") else ""}">{emph(b["text"])}</div>'


def text(c, b):
    i = c.uid(b)
    c.css.append(f"#{i}{{font-size:{c.px(b.get('size', 54))};}}")
    c.anim(f"#{i}", b, "rise")
    return f'<div id="{i}" class="blk text f-{b.get("font", "body")} {b.get("class", "")}" style="{c.box(b)}{"color:" + b["color"] + ";" if b.get("color") else ""}">{emph(b["text"])}</div>'


def kinetic(c, b):
    """Words appear as they are spoken. 'line': script line index (default: the scene's line). *word* = emphasis."""
    i = c.uid(b)
    li = b.get("line", c.s.get("line", 0))
    raw = c.P.script[li].split() if li < len(c.P.script) else b.get("text", "").split()
    spoken = [w for w in c.P.words if w["line"] == li]
    times, spans = [], []
    for k, w in enumerate(raw):
        t = spoken[k]["s"] - 0.04 if k < len(spoken) else c.s["_t0"] + 0.1 + 0.25 * k
        times.append(round(t, 3))
        em = w.startswith("*") and w.rstrip(".,!?;:").endswith("*")
        spans.append(f'<span class="w{" em big" if em else ""}">{esc(w.replace("*", ""))}</span>')
    c.css.append(f"#{i}{{font-size:{c.px(b.get('size', 96))};}}")
    # ghost: the line sits faintly on screen before it is spoken, so the frame is never empty
    kind = b.get("enter", "ghostpop" if b.get("ghost", True) else "pop")
    c.js.append(f'S.words(tl,"#{i}","{kind}",{json.dumps(times)},0.28);')
    cls = " left" if b.get("align") == "left" else ""
    return f'<div id="{i}" class="blk kinetic{cls} f-{b.get("font", "display")} {b.get("class", "")}" style="{c.box(b, 0.88)}">{" ".join(spans)}</div>'


def image(c, b):
    i = c.uid(b)
    src = c.asset(b["src"])
    frame = b.get("frame", "none")
    treat = b.get("treat", "")
    t = c.anim(f"#{i}", b, "drop" if frame != "none" else "fade", 0.5)
    if b.get("kenburns", frame == "none"):
        kb = b.get("kb", [[1.0, 0, 0], [1.12, -2, -2]])
        c.js.append(f'S.kenburns(tl,"#{i} img",{json.dumps(kb[0])},{json.dumps(kb[1])},{t:.3f},{c.s["_t1"] + 0.6:.3f});')
    fit = b.get("fit", "cover")
    h = f'class="imwrap fixedh" style="height:{b["h"] * 100:.2f}%;"' if "h" in b else 'class="imwrap"'
    clip = ""
    if frame == "torn":
        pts = []
        for k in range(21):  # deterministic jagged top/bottom edges
            pts.append(f"{k * 5}% {1.5 + 1.5 * math.sin(k * 7.3 + len(i)):.1f}%")
        for k in range(20, -1, -1):
            pts.append(f"{k * 5}% {98.5 - 1.5 * math.sin(k * 5.1 + len(i)):.1f}%")
        clip = f"clip-path:polygon({','.join(pts)});"
    return (f'<div id="{i}" class="blk image frame-{frame} treat-{treat}" style="{c.box(b, 0.84)}{clip}">'
            f'<div {h}><img src="{src}" style="object-fit:{fit}"/></div>'
            + (f'<div class="cap f-hand">{esc(b["label"])}</div>' if b.get("label") else "") + "</div>")


def video(c, b):
    i = c.uid(b)
    src = c.asset(b["src"])
    t0 = c.s["_t0"] - 0.6
    c.anim(f"#{i}", b, "fade", 0.4)
    return (f'<div id="{i}" class="blk image frame-{b.get("frame", "none")}" style="{c.box(b, 1.0)}">'
            f'<div class="imwrap fixedh" style="height:{b.get("h", 1) * 100:.0f}%"><video id="{i}_v" class="clip" muted src="{src}" data-start="{max(0, t0):.3f}" '
            f'data-duration="{c.s["_dur"] + 1.2:.3f}" data-media-start="{b.get("from", 0)}" style="object-fit:{b.get("fit", "cover")}"></video></div></div>')


def number(c, b):
    i = c.uid(b)
    val = str(b["value"])
    m = re.search(r"-?[\d,]*\.?\d+", val)
    t = c.anim(f"#{i}", b, "slam", 0.3)
    if m:
        num = float(m.group().replace(",", ""))
        dec = len(m.group().split(".")[1]) if "." in m.group() else 0
        fmt = dict(dec=dec, comma="," in m.group() or num >= 10000, prefix=val[:m.start()], suffix=val[m.end():])
        c.js.append(f'S.count(tl,"#{i} .num",{num},{t:.3f},{b.get("count", 0.9)},{json.dumps(fmt)});')
    c.css.append(f"#{i} .num{{font-size:{c.px(b.get('size', 220))};}} #{i} .lab{{font-size:{c.px(b.get('label_size', 46))};}}")
    lab = f'<div class="lab">{emph(b["label"])}</div>' if b.get("label") else ""
    return f'<div id="{i}" class="blk number f-{b.get("font", "display")}" style="{c.box(b, 0.9)}{"color:" + b["color"] + ";" if b.get("color") else ""}"><div class="num">{esc(val)}</div>{lab}</div>'


def chart(c, b):
    """kind: bar | hbar | line | pie. data: [[label, value], ...]. Bars grow on 'at', in order."""
    i = c.uid(b)
    kind, data = b.get("kind", "bar"), b.get("data") or [["", 1]]
    W, Hh = 1000, 700
    t = c.anim(f"#{i}", b, "fade", 0.3)
    vmax = max(v for _, v in data) or 1
    acc = b.get("color", "var(--accent)")
    svg = []
    if kind in ("bar", "hbar"):
        n = len(data); gap = 0.28
        for k, (lab, v) in enumerate(data):
            col = (b.get("colors") or [acc])[k % len(b.get("colors") or [acc])]
            if kind == "bar":
                bw = W / n * (1 - gap); x = W / n * k + W / n * gap / 2; h = (Hh - 120) * v / vmax; y = Hh - 70 - h
                svg.append(f'<rect class="bar" x="{x:.1f}" y="{Hh - 70:.1f}" width="{bw:.1f}" height="0" rx="6" fill="{col}" data-y="{y:.1f}" data-h="{h:.1f}"/>')
                svg.append(f'<text x="{x + bw / 2:.1f}" y="{Hh - 22}" class="axl" text-anchor="middle">{esc(lab)}</text>')
                svg.append(f'<text x="{x + bw / 2:.1f}" y="{y - 14:.1f}" class="val" text-anchor="middle">{esc(b.get("fmt", "{}").format(v))}</text>')
            else:
                bh = Hh / n * (1 - gap); y = Hh / n * k + Hh / n * gap / 2; w = (W - 300) * v / vmax
                svg.append(f'<rect class="hbar" x="260" y="{y:.1f}" width="0" height="{bh:.1f}" rx="6" fill="{col}" data-w="{w:.1f}"/>')
                svg.append(f'<text x="245" y="{y + bh * 0.65:.1f}" class="axl" text-anchor="end">{esc(lab)}</text>')
                svg.append(f'<text x="{270 + w:.1f}" y="{y + bh * 0.65:.1f}" class="val">{esc(b.get("fmt", "{}").format(v))}</text>')
        if kind == "hbar":  # grow by attributes (SVG transforms + GSAP origins are unreliable)
            c.js.append(f'document.querySelectorAll("#{i} rect.hbar").forEach((r,k)=>tl.to(r,{{attr:{{width:+r.dataset.w}},duration:0.6,ease:"power3.out"}},{t + 0.15:.3f}+k*0.12));')
        else:
            c.js.append(f'document.querySelectorAll("#{i} rect.bar").forEach((r,k)=>tl.to(r,{{attr:{{y:+r.dataset.y,height:+r.dataset.h}},duration:0.6,ease:"power3.out"}},{t + 0.15:.3f}+k*0.12));')
        c.js.append(f'tl.fromTo("#{i} .val",{{opacity:0}},{{opacity:1,duration:0.3,stagger:0.12}},{t + 0.5:.3f});')
    elif kind == "line":
        pts = [(60 + (W - 120) * k / max(1, len(data) - 1), Hh - 80 - (Hh - 160) * v / vmax) for k, (_, v) in enumerate(data)]
        d = "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        svg.append(f'<path class="ln" d="{d}" fill="none" stroke="{acc}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>')
        for (x, y), (lab, v) in zip(pts, data):
            svg.append(f'<text x="{x:.1f}" y="{Hh - 22}" class="axl" text-anchor="middle">{esc(lab)}</text>')
        x, y = pts[-1]
        svg.append(f'<circle class="dot" cx="{x:.1f}" cy="{y:.1f}" r="16" fill="{acc}"/><text x="{x - 20:.1f}" y="{y - 30:.1f}" class="val" text-anchor="end">{esc(b.get("fmt", "{}").format(data[-1][1]))}</text>')
        c.js.append(f'S.draw(tl,"#{i} path.ln",{t + 0.1:.3f},{b.get("draw", 1.4)});')
        c.js.append(f'tl.fromTo("#{i} .dot,#{i} .val",{{opacity:0,scale:0}},{{opacity:1,scale:1,duration:0.3,transformOrigin:"50% 50%"}},{t + b.get("draw", 1.4):.3f});')
    elif kind == "lines":  # several series: {"series": {"India": [[x, y], ...], "China": [...]}}; labels sit at line ends
        ser = b["series"]; allp = [p for v in ser.values() for p in v]
        x0, x1 = min(p[0] for p in allp), max(p[0] for p in allp)
        y0 = b.get("ymin", min(p[1] for p in allp)); y1 = max(p[1] for p in allp)
        X = lambda x: 70 + (W - 260) * (x - x0) / max(1e-9, x1 - x0)
        Y = lambda y: Hh - 80 - (Hh - 150) * (y - y0) / max(1e-9, y1 - y0)
        cols = b.get("colors") or ["var(--accent)", "var(--accent2)", "var(--ink)"]
        ends = sorted(((Y(p[-1][1]), k) for k, p in enumerate(ser.values())))  # keep end labels apart
        lab_y, last = {}, -1e9
        for yv, k in ends:
            last = max(yv, last + 56); lab_y[k] = last
        for k, (name, pts) in enumerate(ser.items()):
            d = "M" + "L".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in pts)
            svg.append(f'<path class="ln ln{k}" d="{d}" fill="none" stroke="{cols[k % len(cols)]}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>')
            lx, ly = pts[-1]
            svg.append(f'<text class="val lab{k}" x="{X(lx) + 16:.1f}" y="{lab_y[k] + 14:.1f}" fill="{cols[k % len(cols)]}" style="fill:{cols[k % len(cols)]}">{esc(name)}</text>')
            c.js.append(f'S.draw(tl,"#{i} path.ln{k}",{t + 0.1:.3f},{b.get("draw", 1.6)});')
            c.js.append(f'tl.fromTo("#{i} .lab{k}",{{opacity:0}},{{opacity:1,duration:0.3}},{t + b.get("draw", 1.6):.3f});')
        for xv in b.get("xticks", [x0, x1]):
            svg.append(f'<text x="{X(xv):.1f}" y="{Hh - 22}" class="axl" text-anchor="middle">{esc(xv)}</text>')
    elif kind == "pie":
        tot = sum(v for _, v in data); a0 = -90; R = 260; cx, cy = W / 2, Hh / 2
        for k, (lab, v) in enumerate(data):
            col = (b.get("colors") or ["var(--accent)", "var(--ink)", "var(--accent2)", "#888"])[k % 4]
            frac = v / tot; circ = 2 * math.pi * R / 2
            svg.append(f'<circle class="arc" r="{R / 2}" cx="{cx}" cy="{cy}" fill="none" stroke="{col}" stroke-width="{R}" '
                       f'stroke-dasharray="{circ * frac:.2f} {circ:.2f}" transform="rotate({a0:.1f} {cx} {cy})"/>')
            mid = math.radians(a0 + 180 * frac * 2 / 2 * 1)
            svg.append(f'<text x="{cx + math.cos(math.radians(a0 + 180 * frac)) * (R + 70):.0f}" y="{cy + math.sin(math.radians(a0 + 180 * frac)) * (R + 70):.0f}" class="val" text-anchor="middle">{esc(lab)} {round(frac * 100)}%</text>')
            a0 += 360 * frac
        c.js.append(f'tl.fromTo("#{i} circle.arc",{{opacity:0,scale:0.6,transformOrigin:"50% 50%"}},{{opacity:1,scale:1,duration:0.5,stagger:0.15,ease:"back.out(1.6)"}},{t + 0.1:.3f});')
        c.js.append(f'tl.fromTo("#{i} .val",{{opacity:0}},{{opacity:1,duration:0.3,stagger:0.15}},{t + 0.5:.3f});')
    ttl = f'<div class="ctitle">{emph(b["title"])}</div>' if b.get("title") else ""
    return f'<div id="{i}" class="blk chart" style="{c.box(b, 0.9)}">{ttl}<svg viewBox="0 0 {W} {Hh}">{"".join(svg)}</svg></div>'


def map_(c, b):
    """World/country map. focus: [countries] to frame; highlight: [{name, at, color}]; pins: [{lon, lat, label, at}];
    route: {points: [[lon,lat],...], at, dur}; zoom: {to: [countries], at} for a camera move inside the map."""
    i = c.uid(b)
    detail = b.get("detail", "50m")
    C = countries(detail)
    W, Hh = (1000, int(1000 * c.H / c.W)) if b.get("full", True) else (1000, 1000)
    bb = b.get("bbox") or bbox_of(b.get("focus", []), detail) if b.get("focus") or b.get("bbox") else (-170, -58, 180, 80)
    M = Map(bb, W, Hh)
    t = c.anim(f"#{i}", b, "fade", 0.4)
    hl = {h["name"]: h for h in b.get("highlight", [])}
    paths = []
    for k, (name, polys) in enumerate(C.items()):
        d = M.path(polys)
        if not d:
            continue
        cls = "land hl" if name in hl else "land"
        paths.append(f'<path id="{i}_c{k}" class="{cls}" data-name="{esc(name)}" d="{d}"/>')
        if name in hl:
            ht = c.t(hl[name].get("at"), f"{b['id']}.{name}")
            col = hl[name].get("color", "var(--accent)")
            c.js.append(f'tl.fromTo("#{i}_c{k}",{{fill:"var(--land)"}},{{fill:"{col}",duration:0.5}},{ht:.3f});')
    extra = []
    if b.get("route"):
        r = b["route"]; pts = [M.xy(lo, la) for lo, la in r["points"]]
        d = "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) if not r.get("curve", True) else _curve(pts)
        extra.append(f'<path class="route" d="{d}"/>')
        c.js.append(f'S.draw(tl,"#{i} path.route",{c.t(r.get("at"), b["id"] + ".route"):.3f},{r.get("dur", 2.0)});')
    for k, p in enumerate(b.get("pins", [])):
        x, y = M.xy(p["lon"], p["lat"])
        pt = c.t(p.get("at"), f"{b['id']}.pin{k}")
        extra.append(f'<g id="{i}_p{k}" class="pin"><circle cx="{x:.1f}" cy="{y:.1f}" r="12"/><circle class="ring" cx="{x:.1f}" cy="{y:.1f}" r="12"/>'
                     + (f'<text x="{x + 22:.1f}" y="{y + 10:.1f}">{esc(p["label"])}</text>' if p.get("label") else "") + "</g>")
        c.js.append(f'tl.fromTo("#{i}_p{k}",{{opacity:0,scale:0,transformOrigin:"{x:.0f}px {y:.0f}px"}},{{opacity:1,scale:1,duration:0.35,ease:"back.out(2.5)"}},{pt:.3f});')
        c.js.append(f'tl.fromTo("#{i}_p{k} .ring",{{attr:{{r:12}},opacity:0.9}},{{attr:{{r:60}},opacity:0,duration:1.2,ease:"power1.out"}},{pt + 0.1:.3f});')
    if b.get("zoom"):
        z = b["zoom"]; zb = z.get("bbox") or bbox_of(z["to"], detail, 1.0)
        (x0, y0), (x1, y1) = M.xy(zb[0], zb[3]), M.xy(zb[2], zb[1])
        s = min(W / max(1, x1 - x0), Hh / max(1, y1 - y0)) * 0.85
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        zt = c.t(z.get("at"), b["id"] + ".zoom")
        c.js.append(f'tl.to("#{i} g.world",{{attr:{{transform:"translate({W / 2:.1f} {Hh / 2:.1f}) scale({s:.3f}) translate({-cx:.1f} {-cy:.1f})"}},duration:{z.get("dur", 1.6)},ease:"power2.inOut"}},{zt:.3f});')
    return (f'<div id="{i}" class="blk map" style="{c.box(b, 1.0)}"><svg viewBox="0 0 {W} {Hh}" preserveAspectRatio="xMidYMid slice">'
            f'<g class="world" transform="translate(0 0) scale(1) translate(0 0)">{"".join(paths)}{"".join(extra)}</g></svg></div>')


def _curve(pts):
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2 - math.hypot(x1 - x0, y1 - y0) * 0.18
        d += f"Q{mx:.1f},{my:.1f} {x1:.1f},{y1:.1f}"
    return d


def quote(c, b):
    """Clipping / quote card; 'hl' phrase gets a highlighter sweep on 'hl_at'."""
    i = c.uid(b)
    txt = esc(b["text"])
    if b.get("hl"):
        txt = txt.replace(esc(b["hl"]), f'<span class="hl">{esc(b["hl"])}</span>', 1)
    t = c.anim(f"#{i}", b, "drop", 0.45)
    c.css.append(f"#{i}{{font-size:{c.px(b.get('size', 44))};}}")
    if b.get("hl"):
        c.js.append(f'S.highlight(tl,"#{i} .hl",{c.t(b.get("hl_at"), b["id"] + ".hl") if b.get("hl_at") else t + 0.6:.3f});')
    src = f'<div class="src">{esc(b["source"])}</div>' if b.get("source") else ""
    return f'<div id="{i}" class="blk quote f-{b.get("font", "serif")} card-{b.get("card", "paper")}" style="{c.box(b, 0.82)}">{txt}{src}</div>'


def list_(c, b):
    i = c.uid(b)
    items = b["items"]
    ats = b.get("ats") or [None] * len(items)
    c.css.append(f"#{i}{{font-size:{c.px(b.get('size', 50))};}}")
    lis = []
    for k, (it, at) in enumerate(zip(items, ats)):
        t = c.t(at, f"{b['id']}.{k}") if at else c.t(b.get("at"), b["id"]) + 0.5 * k
        c.js.append(f'S.enter(tl,"#{i}_{k}","{b.get("enter", "slide-l")}",{t:.3f},0.4);')
        lis.append(f'<li id="{i}_{k}">{emph(it)}</li>')
    return f'<ul id="{i}" class="blk list f-{b.get("font", "body")}" style="{c.box(b, 0.82)}">{"".join(lis)}</ul>'


def lowerthird(c, b):
    i = c.uid(b)
    c.anim(f"#{i}", b, "slide-l", 0.5)
    b.setdefault("y", 0.72); b.setdefault("x", 0.36); b.setdefault("w", 0.62)
    return (f'<div id="{i}" class="blk lowerthird" style="{c.box(b)}"><div class="lt1 f-display">{esc(b["name"])}</div>'
            f'<div class="lt2 f-body">{esc(b.get("role", ""))}</div></div>')


def compare(c, b):
    """Two sides: [{src|text, label}, {...}] with a divider wipe."""
    i = c.uid(b)
    t = c.anim(f"#{i}", b, "fade", 0.3)
    sides = []
    for k, sd in enumerate(b["sides"][:2]):
        inner = f'<img src="{c.asset(sd["src"])}"/>' if sd.get("src") else f'<div class="ctext f-display">{emph(sd.get("text", ""))}</div>'
        sides.append(f'<div class="side side{k}">{inner}<div class="slab f-display">{esc(sd.get("label", ""))}</div></div>')
        c.js.append(f'S.enter(tl,"#{i} .side{k}","{"slide-l" if k == 0 else "slide-r"}",{t + 0.15 + 0.35 * k:.3f},0.5);')
    return f'<div id="{i}" class="blk compare" style="{c.box(b, 0.94)}">{"".join(sides)}<div class="vs f-display">{esc(b.get("vs", "VS"))}</div></div>'


def callout(c, b):
    """Highlight a region (screen demos, diagrams): ring/box at x,y with label; optional zoom on the scene."""
    i = c.uid(b)
    t = c.anim(f"#{i}", b, "pop", 0.35)
    shape = b.get("shape", "ring")
    lab = f'<div class="clab f-body">{esc(b["label"])}</div>' if b.get("label") else ""
    return f'<div id="{i}" class="blk callout {shape}" style="{c.box(b, 0.25)}{"height:" + str(b.get("h", 0.08) * 100) + "%;" if shape == "box" else ""}">{lab}</div>'


def shape(c, b):
    """kind: circle | underline | arrow | cross | bracket - drawn like a marker on the word."""
    i = c.uid(b)
    k = b.get("kind", "circle")
    col = b.get("color", "var(--marker)")
    sw = b.get("width", 9)
    if k == "circle":
        el = f'<ellipse cx="500" cy="300" rx="470" ry="270" transform="rotate(-4 500 300)"/>'
    elif k == "underline":
        el = '<path d="M20,300 C300,280 700,320 980,290"/>'
    elif k == "arrow":
        el = '<path d="M60,520 C300,480 600,300 900,90"/><path d="M780,80 L905,85 L870,205"/>'
    elif k == "cross":
        el = '<path d="M80,80 L920,520"/><path d="M920,80 L80,520"/>'
    else:
        el = '<path d="M60,40 L20,40 L20,560 L60,560"/>'
    t = c.t(b.get("at"), b["id"])
    c.js.append(f'S.draw(tl,"#{i} path,#{i} ellipse",{t:.3f},{b.get("dur", 0.6)});')
    return (f'<div id="{i}" class="blk shape" style="{c.box(b, 0.5)}height:{b.get("h", 0.2) * 100:.1f}%;">'
            f'<svg viewBox="0 0 1000 600" preserveAspectRatio="none"><g fill="none" stroke="{col}" stroke-width="{sw * 3}" '
            f'stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke">{el}</g></svg></div>')


def code(c, b):
    i = c.uid(b)
    t = c.anim(f"#{i}", b, "rise", 0.4)
    c.css.append(f"#{i}{{font-size:{c.px(b.get('size', 34))};}}")
    c.js.append(f'S.type(tl,"#{i} .typed",{t + 0.3:.3f},{b.get("cps", 30)});')
    return f'<div id="{i}" class="blk code f-mono" style="{c.box(b, 0.88)}"><div class="bar"><i></i><i></i><i></i></div><pre class="typed">{esc(b["text"])}</pre></div>'


def timeline(c, b):
    """events: [{year, label, at}] along a line that draws itself."""
    i = c.uid(b)
    ev = b["events"]
    t = c.anim(f"#{i}", b, "fade", 0.3)
    c.js.append(f'S.draw(tl,"#{i} .tline",{t:.3f},{b.get("dur", 1.2)});')
    items = []
    for k, e in enumerate(ev):
        x = 6 + 88 * k / max(1, len(ev) - 1)
        et = c.t(e.get("at"), f"{b['id']}.{k}") if e.get("at") else t + 0.3 + 0.45 * k
        c.js.append(f'S.enter(tl,"#{i}_{k}","pop",{et:.3f},0.35);')
        items.append(f'<div id="{i}_{k}" class="tev" style="left:{x:.1f}%"><div class="ty f-display">{esc(e["year"])}</div><div class="tdot"></div><div class="tl f-body">{esc(e.get("label", ""))}</div></div>')
    return (f'<div id="{i}" class="blk timeline" style="{c.box(b, 0.92)}"><svg viewBox="0 0 1000 20" preserveAspectRatio="none">'
            f'<path class="tline" d="M0,10 L1000,10"/></svg>{"".join(items)}</div>')


def box(c, b):
    i = c.uid(b)
    c.anim(f"#{i}", b, b.get("enter", "wipe"), 0.4)
    return f'<div id="{i}" class="blk box" style="{c.box(b, 0.5)}background:{b.get("color", "var(--accent)")};height:{b.get("h", 0.1) * 100:.1f}%"></div>'


TYPES = dict(title=title, text=text, kinetic=kinetic, image=image, video=video, number=number, chart=chart, map=map_,
             quote=quote, list=list_, lowerthird=lowerthird, compare=compare, callout=callout, shape=shape, code=code,
             timeline=timeline, box=box)


# ------------------------------------------------------------------ tech-brief blocks (flat sticker look)
from .icons import svg as _icon


def icon(c, b):
    """Flat sticker icon: name (folder file laptop monitor phone cursor bolt lock star check cross warning play zip cloud chip
    server battery wifi gear code search mail user chart globe money heart clock rocket), color, glow (dark scenes)."""
    i = c.uid(b)
    c.anim(f"#{i}", b, "pop", 0.4)
    if b.get("float", True):  # idle bob so nothing is ever still
        c.js.append(f'tl.to("#{i} .ico",{{y:-10,duration:1.1,ease:"sine.inOut",yoyo:true,repeat:{max(1, int(c.s["_dur"] / 1.1))}}},{c.s["_t0"]:.3f});')
    return f'<div id="{i}" class="blk icon{" glow" if b.get("glow") else ""}" style="{c.box(b, 0.3)}">{_icon(b["name"], b.get("color"))}' \
           + (f'<div class="ilab f-display">{esc(b["label"])}</div>' if b.get("label") else "") + "</div>"


def window(c, b):
    """App window / card: title, rows (text lines; '`code`' rows in mono, '-' = bar), kind (app | code | warn),
    row_at: [word, ...] lands each row on its word (else rows stagger in)."""
    i = c.uid(b)
    t = c.anim(f"#{i}", b, "rise", 0.45)
    rows = []
    for k, r in enumerate(b.get("rows", [])):
        if r == "-":
            rows.append('<div class="wbar"><i></i></div>')
        elif r.startswith("`"):
            rows.append(f'<div class="wrow mono">{esc(r.strip("`"))}</div>')
        else:
            rows.append(f'<div class="wrow">{emph(r)}</div>')
    if b.get("row_at"):  # each row lands on its own word
        for k, w in enumerate(b["row_at"]):
            c.js.append(f'tl.fromTo("#{i} .wb > :nth-child({k + 1})",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:0.25}},{c.t(w, b["id"]):.3f});')
    elif b.get("stagger", True):
        c.js.append(f'tl.fromTo("#{i} .wrow,#{i} .wbar",{{opacity:0,x:-20}},{{opacity:1,x:0,duration:0.25,stagger:0.12}},{t + 0.25:.3f});')
    c.css.append(f"#{i}{{font-size:{c.px(b.get('size', 48))};}}")
    kind = b.get("kind", "app")
    head = {"warn": "⚠ " + b.get("title", "Warning")}.get(kind, b.get("title", ""))
    return f'<div id="{i}" class="blk window w-{kind}" style="{c.box(b, 0.78)}"><div class="wtitle"><span class="dots"><i></i><i></i><i></i></span>{esc(head)}</div><div class="wbody wb">{"".join(rows)}</div></div>'


def race(c, b):
    """Speed race: items [{label, secs, color}] - bars fill in proportion to their time, timers count up, winner flagged.
    speed: real seconds -> screen seconds (default: the slowest finishes in 2.4 s)."""
    i = c.uid(b)
    t = c.anim(f"#{i}", b, "fade", 0.3)
    items = b["items"]; slow = max(x["secs"] for x in items)
    k = b.get("speed", 2.4 / slow)
    out = []
    for j, x in enumerate(items):
        d = max(0.2, x["secs"] * k)
        col = x.get("color", "var(--accent)" if j == 0 else "var(--ink)")
        out.append(f'<div class="rrow"><div class="rlab f-display">{esc(x["label"])}<span class="rt" id="{i}_t{j}">0.0 s</span></div>'
                   f'<div class="rtrack"><div class="rfill" id="{i}_f{j}" style="background:{col}"></div></div>'
                   f'<div class="rdone f-display" id="{i}_d{j}">{esc(x.get("done", "DONE"))}</div></div>')
        c.js.append(f'tl.fromTo("#{i}_f{j}",{{scaleX:0}},{{scaleX:1,duration:{d:.2f},ease:"none"}},{t + 0.3:.3f});')
        c.js.append(f'S.count(tl,"#{i}_t{j}",{x["secs"]},{t + 0.3:.3f},{d:.2f},{{"dec":1,"suffix":" s"}});')
        c.js.append(f'S.enter(tl,"#{i}_d{j}","pop",{t + 0.3 + d:.3f},0.3);')
    c.css.append(f"#{i}{{font-size:{c.px(b.get('size', 56))};}}")
    return f'<div id="{i}" class="blk race" style="{c.box(b, 0.84)}">{"".join(out)}</div>'


def fly(c, b):
    """An icon travels along a dotted arc from 'from' [x, y] to 'to' [x, y] (fractions); 'bend' lifts the arc."""
    i = c.uid(b)
    (x0, y0), (x1, y1) = b["from"], b["to"]
    W, H = c.W, c.H
    bend = b.get("bend", 0.25)
    mx, my = (x0 + x1) / 2 * W, (y0 + y1) / 2 * H - bend * abs(x1 - x0) * W
    p0, p1 = (x0 * W, y0 * H), (x1 * W, y1 * H)
    pts = [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * mx + u * u * p1[0], (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * my + u * u * p1[1])
           for u in [k / 24 for k in range(25)]]
    t = c.t(b.get("at"), b["id"]); d = b.get("dur", 1.4)
    c.js.append(f'S.draw(tl,"#{i} path",{t:.3f},{d * 0.6:.2f});')
    kf = ",".join(f'{{x:{x - p0[0]:.1f},y:{y - p0[1]:.1f},duration:{d / 24:.3f}}}' for x, y in pts)
    c.js.append(f'tl.fromTo("#{i}_o",{{opacity:0}},{{opacity:1,duration:0.1}},{t:.3f});tl.to("#{i}_o",{{keyframes:[{kf}],ease:"power1.inOut"}},{t:.3f});')
    s = b.get("size", 0.12) * W
    return (f'<div id="{i}" class="blk fly" style="left:0;top:0;width:100%;height:100%;z-index:{b.get("z", 6)}">'
            f'<svg viewBox="0 0 {W} {H}" style="position:absolute;inset:0;width:100%;height:100%"><path d="M{p0[0]:.0f},{p0[1]:.0f} Q{mx:.0f},{my:.0f} {p1[0]:.0f},{p1[1]:.0f}" '
            f'fill="none" stroke="var(--ink)" stroke-width="{4 * c.U:.1f}" stroke-dasharray="{3 * c.U:.0f} {12 * c.U:.0f}" stroke-linecap="round"/></svg>'
            f'<div id="{i}_o" class="flyo" style="position:absolute;left:{p0[0] - s / 2:.0f}px;top:{p0[1] - s / 2:.0f}px;width:{s:.0f}px;opacity:0">{_icon(b.get("icon", "file"))}</div></div>')


def cursor(c, b):
    """Pointer glides from 'from' to 'to' [x, y] fractions and clicks (ring pulse) on its word."""
    i = c.uid(b)
    (x0, y0), (x1, y1) = b.get("from", [0.8, 0.9]), b["to"]
    t = c.t(b.get("at"), b["id"]); d = b.get("dur", 0.7)
    dx, dy = (x1 - x0) * c.W, (y1 - y0) * c.H
    c.js.append(f'tl.fromTo("#{i}",{{opacity:0}},{{opacity:1,duration:0.15}},{t - d:.3f});')
    c.js.append(f'tl.fromTo("#{i}",{{x:0,y:0}},{{x:{dx:.0f},y:{dy:.0f},duration:{d},ease:"power2.inOut"}},{t - d:.3f});')
    c.js.append(f'tl.fromTo("#{i} .ring",{{scale:0.2,opacity:1}},{{scale:2.2,opacity:0,duration:0.5}},{t:.3f});tl.fromTo("#{i} .ico",{{scale:1}},{{scale:0.85,duration:0.08,yoyo:true,repeat:1}},{t:.3f});')
    s = b.get("size", 0.09) * c.W
    return (f'<div id="{i}" class="blk cursor" style="left:{x0 * c.W - s * 0.25:.0f}px;top:{y0 * c.H - s * 0.1:.0f}px;width:{s:.0f}px;z-index:{b.get("z", 30)}">'
            f'<div class="ring"></div>{_icon("cursor")}</div>')


def sticker(c, b):
    """Tilted badge: text, color, rot."""
    i = c.uid(b)
    c.anim(f"#{i}", b, "slam", 0.3)
    c.css.append(f"#{i}{{font-size:{c.px(b.get('size', 54))};}}")
    b.setdefault("rot", -6)
    return f'<div id="{i}" class="blk sticker f-display" style="{c.box(b, 0.5)}background:{b.get("color", "var(--icon-yellow,#ffc533)")};width:auto">{emph(b["text"])}</div>'


# ------------------------------------------------------------------ build-up-3d overlays (follow 3D anchors)
def _anchor_track(c, b, i):
    """If the block names a 3D anchor, make its element follow that point (positions exported by the 3D renderer)."""
    if not b.get("anchor"):
        return None
    tr = c.anchor(b["anchor"])
    if not tr:
        c.P.warn.append(f"{b['id']}: anchor '{b['anchor']}' not found (render the scene's clip first)")
        return None
    fps, a0, pts = tr["fps"], tr["t0"], tr["pts"]
    step = 2
    kf = ",".join(f'{{left:"{p[0]:.1f}px",top:"{p[1]:.1f}px",duration:{step / fps:.4f}}}' for p in pts[::step])
    c.js.append(f'tl.set("#{i}",{{left:"{pts[0][0]:.1f}px",top:"{pts[0][1]:.1f}px"}},{a0:.3f});tl.to("#{i}",{{keyframes:[{kf}],ease:"none"}},{a0:.3f});')
    return pts[0]


def label(c, b):
    """Callout with a leader line: text, anchor (3D point) or x, y; dx, dy = where the text sits relative to the point (px at 1080)."""
    i = c.uid(b)
    dx, dy = b.get("dx", 140) * c.U, b.get("dy", -110) * c.U
    c.anim(f"#{i}", b, "pop", 0.3)
    c.js.append(f'S.draw(tl,"#{i} line",{c.t(b.get("at"), b["id"]):.3f},0.3);')
    _anchor_track(c, b, i)
    x, y = b.get("x", 0.5) * c.W, b.get("y", 0.5) * c.H
    c.css.append(f"#{i} .ltext{{font-size:{c.px(b.get('size', 60))};}}")
    side = "left" if dx >= 0 else "right"
    return (f'<div id="{i}" class="blk label3d" style="left:{x:.0f}px;top:{y:.0f}px;z-index:{b.get("z", 20)}">'
            f'<svg class="lline" style="overflow:visible;position:absolute;left:0;top:0" width="1" height="1"><line x1="0" y1="0" x2="{dx:.0f}" y2="{dy:.0f}"/></svg>'
            f'<div class="ldot"></div><div class="ltext f-display" style="left:{dx:.0f}px;top:{dy:.0f}px;transform:translate({"0" if side == "left" else "-100%"},-50%)">{emph(b["text"])}</div></div>')


def checklist(c, b):
    """Parts built so far: items [{text, at}] - an item with at '+0' is already done when the scene starts."""
    i = c.uid(b)
    c.css.append(f"#{i}{{font-size:{c.px(b.get('size', 46))};}}")
    lis = []
    for k, it in enumerate(b["items"]):
        it = it if isinstance(it, dict) else {"text": it}
        t = c.t(it.get("at", "+0"), f"{b['id']}.{k}")
        c.js.append(f'S.enter(tl,"#{i}_{k}","slide-l",{t:.3f},0.35);tl.fromTo("#{i}_{k} .tick",{{scale:0}},{{scale:1,duration:0.3,ease:"back.out(3)"}},{t + 0.15:.3f});')
        lis.append(f'<div class="citem" id="{i}_{k}"><span class="tick"><svg viewBox="0 0 20 20"><path d="M4 10.5l4 4 8-9" fill="none" stroke="#062" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/></svg></span>{esc(it["text"])}</div>')
    b.setdefault("x", 0.06); b.setdefault("y", 0.3)  # below the bubbly captions (0.22)
    return f'<div id="{i}" class="blk checklist f-display" style="left:{b["x"] * 100:.1f}%;top:{b["y"] * 100:.1f}%;z-index:{b.get("z", 25)}">{"".join(lis)}</div>'


def gauge(c, b):
    """Round dial: value, max, unit, label; needle sweeps and number counts on 'at'. anchor/x/y place it."""
    i = c.uid(b)
    t = c.anim(f"#{i}", b, "pop", 0.35)
    v, mx = float(b["value"]), float(b.get("max", b["value"] * 1.25))
    ang = -120 + 240 * min(1, v / mx)
    c.js.append(f'tl.fromTo("#{i} .needle",{{attr:{{transform:"rotate(-120 100 100)"}}}},{{attr:{{transform:"rotate({ang:.1f} 100 100)"}},duration:{b.get("count", 1.0)},ease:"power2.out"}},{t + 0.1:.3f});')
    c.js.append(f'S.count(tl,"#{i} .gv",{v},{t + 0.1:.3f},{b.get("count", 1.0)},{{"dec":{b.get("dec", 0)},"comma":true}});')
    ticks = "".join(f'<line x1="100" y1="22" x2="100" y2="34" transform="rotate({-120 + 24 * k} 100 100)"/>' for k in range(11))
    _anchor_track(c, b, i)
    return (f'<div id="{i}" class="blk gauge" style="{c.box(b, 0.3)}"><svg viewBox="0 0 200 200"><circle cx="100" cy="100" r="88" class="gface"/>'
            f'<path d="M37.6 136 A72 72 0 1 1 162.4 136" class="garc"/>{ticks}<line class="needle" x1="100" y1="100" x2="100" y2="36" transform="rotate(-120 100 100)"/><circle cx="100" cy="100" r="9" class="hub"/></svg>'
            f'<div class="gv f-display">0</div><div class="gu f-body">{esc(b.get("unit", ""))}</div></div>')


def readout(c, b):
    """LCD-style number box (e.g. a scale reading): value ('0.6 lb'), label; counts to the value on 'at'."""
    i = c.uid(b)
    t = c.anim(f"#{i}", b, "pop", 0.3)
    val = str(b["value"]); m = re.search(r"-?[\d,]*\.?\d+", val)
    if m:
        num = float(m.group().replace(",", "")); dec = len(m.group().split(".")[1]) if "." in m.group() else 0
        c.js.append(f'S.count(tl,"#{i} .rv",{num},{t + 0.1:.3f},{b.get("count", 0.8)},{json.dumps(dict(dec=dec, prefix=val[:m.start()], suffix=val[m.end():]))});')
    _anchor_track(c, b, i)
    c.css.append(f"#{i} .rv{{font-size:{c.px(b.get('size', 64))};}}")
    return f'<div id="{i}" class="blk readout" style="{c.box(b, 0.36)}"><div class="rv f-mono">{esc(val)}</div>' + \
           (f'<div class="rl f-body">{esc(b["label"])}</div>' if b.get("label") else "") + "</div>"


def force(c, b):
    """Force arrow: dir up|down|left|right, length (px at 1080), color, label; 'to': [{at, length}] grows/shrinks it later."""
    i = c.uid(b)
    t = c.anim(f"#{i}", b, "fade", 0.2)
    L = b.get("length", 240) * c.U
    rot = {"up": 0, "right": 90, "down": 180, "left": 270}[b.get("dir", "up")]
    c.js.append(f'tl.fromTo("#{i} .shaft",{{height:0}},{{height:{L:.0f},duration:0.45,ease:"power2.out"}},{t:.3f});')
    for k, ch in enumerate(b.get("to", [])):
        c.js.append(f'tl.to("#{i} .shaft",{{height:{ch["length"] * c.U:.0f},duration:0.5,ease:"power2.inOut"}},{c.t(ch.get("at"), b["id"] + f".to{k}"):.3f});')
    _anchor_track(c, b, i)
    col = b.get("color", "var(--marker)")
    x, y = b.get("x", 0.5) * c.W, b.get("y", 0.5) * c.H
    return (f'<div id="{i}" class="blk force" style="left:{x:.0f}px;top:{y:.0f}px;z-index:{b.get("z", 18)}"><div class="frot" style="transform:rotate({rot}deg)">'
            f'<div class="shaft" style="background:{col}"><div class="head" style="border-bottom-color:{col}"></div></div></div>'
            + (f'<div class="flab f-display" style="color:{col}">{esc(b["label"])}</div>' if b.get("label") else "") + "</div>")


def mark(c, b):
    """Big check or cross that pops on its word: kind check|cross, anchor or x/y."""
    i = c.uid(b)
    c.anim(f"#{i}", b, "pop", 0.3)
    _anchor_track(c, b, i)
    s = b.get("size", 0.16) * c.W
    x, y = b.get("x", 0.5) * c.W, b.get("y", 0.5) * c.H
    return f'<div id="{i}" class="blk mark" style="left:{x:.0f}px;top:{y:.0f}px;width:{s:.0f}px;margin:{-s / 2:.0f}px 0 0 {-s / 2:.0f}px;z-index:{b.get("z", 22)}">{_icon(b.get("kind", "check"))}</div>'


TYPES.update(icon=icon, window=window, race=race, fly=fly, cursor=cursor, sticker=sticker, label=label, checklist=checklist,
             gauge=gauge, readout=readout, force=force, mark=mark)
