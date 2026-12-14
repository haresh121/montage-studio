"""project.json -> HyperFrames composition (PROJ/hf/index.html) -> MP4.

Scenes are absolute-timed clips on one root timeline. A scene is either built from blocks in HTML, or a pre-rendered
clip from another renderer (Blender, three.js, cairo engines, Manim, footage) placed as a <video> layer, with blocks on
top. Captions, flash layer and the final mix sit above everything.
"""
import json, os, shutil, subprocess, sys
from pathlib import Path
import yaml

from ..project import Project
from . import blocks as B
from . import captions as CAP

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = Path(__file__).resolve().parent / "runtime"
FONTS = ROOT / "fonts"
FONT_FILES = {"Playfair Display": "PlayfairDisplay.ttf", "Playfair Display Italic": "PlayfairDisplay-Italic.ttf", "Inter": "Inter.ttf",
              "Libre Caslon Text": "LibreCaslon.ttf", "Space Mono": "SpaceMono-Bold.ttf", "Special Elite": "SpecialElite-Regular.ttf",
              "Permanent Marker": "PermanentMarker-Regular.ttf", "Anton": "Anton-Regular.ttf", "Montserrat": "Montserrat.ttf",
              "Archivo Black": "ArchivoBlack-Regular.ttf", "DM Serif Display": "DMSerifDisplay-Italic.ttf", "Fredoka": "Fredoka.ttf"}
INDIC = ["Noto Sans Devanagari", "Noto Sans Telugu", "Noto Sans Tamil", "Noto Sans Bengali", "Noto Sans Gujarati",
         "Noto Sans Gurmukhi", "Noto Sans Kannada", "Noto Sans Malayalam", "Noto Sans Oriya"]
TD = {"slide": 0.5, "slide-up": 0.5, "whip": 0.35, "zoom": 0.6, "push": 0.5, "flash": 0.3, "fade": 0.6, "dissolve": 0.8, "cut": 0, "pop": 0.6}
NPX = "npx.cmd" if os.name == "nt" else "npx"


def style(name):
    f = ROOT / "styles" / f"{name}.yaml"
    if not f.exists():
        f = ROOT / "styles" / "editorial-dark.yaml"
    return yaml.safe_load(f.read_text(encoding="utf-8"))


def link(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        if dst.stat().st_mtime >= src.stat().st_mtime and dst.stat().st_size == src.stat().st_size:
            return
        dst.unlink()
    try:
        os.link(src, dst)  # same disk: free; otherwise copy
    except OSError:
        shutil.copy2(src, dst)


def bg_html(c, s, st):
    bg = s.get("bg") or {}
    tex = bg.get("texture", st.get("texture", "none"))
    i = f"bg_{s['id']}"
    inner = ""
    if bg.get("layers"):  # the Vox background secret: topic images, tinted grey, low contrast, plus texture
        for k, a in enumerate(bg["layers"][:3]):
            src = c.asset(a)
            inner += f'<img class="layer l{k}" src="{src}"/>'
        t0, t1 = s["_t0"] - 0.6, s["_t1"] + 0.6
        c.js.append(f'S.kenburns(tl,"#{i} .l0",[1.08,0,0],[1.16,-2,-1],{t0:.3f},{t1:.3f});')
        if len(bg["layers"]) > 1:
            c.js.append(f'S.kenburns(tl,"#{i} .l1",[1.12,0,0],[1.08,2,1],{t0:.3f},{t1:.3f});')
        tex = bg.get("texture", "dust")
    elif bg.get("image"):
        inner = f'<img class="layer full {bg.get("treat", "")}" src="{c.asset(bg["image"])}"/>'
        if bg.get("kenburns", True):
            c.js.append(f'S.kenburns(tl,"#{i} .full",[1.05,0,0],[1.15,-2,-2],{s["_t0"] - 0.6:.3f},{s["_t1"] + 0.6:.3f});')
    elif bg.get("video"):
        inner = (f'<video id="bgv_{s["id"]}" class="clip layer full" muted src="{c.asset(bg["video"])}" data-start="{max(0, s["_t0"] - 0.6):.3f}" '
                 f'data-duration="{s["_dur"] + 1.2:.3f}" data-media-start="{bg.get("from", 0)}"></video>')
    color = bg.get("color", "var(--bg)")
    grad = f"background:linear-gradient(160deg,{bg['gradient'][0]},{bg['gradient'][1]});" if bg.get("gradient") else f"background:{color};"
    return f'<div class="bg tex-{tex} {"dim" if bg.get("dim") else ""}" id="{i}" style="{grad}">{inner}</div>'


def build(proj):
    P = Project(proj)
    st = style(P.d.get("style", "editorial-dark"))
    col, fn = st["colors"], st["fonts"]
    hf = P.p("hf"); (hf / "vendor").mkdir(parents=True, exist_ok=True)
    for f in ("gsap.min.js", "studio.js", "grain.png", "dust.png"):
        link(RUNTIME / f, hf / "vendor" / f)
    faces = []
    for fam, f in FONT_FILES.items():
        link(FONTS / f, hf / "fonts" / f)
        faces.append(f'@font-face{{font-family:"{fam}";src:url(fonts/{f});font-weight:100 900;}}')
    for fam in INDIC:
        f = fam.replace(" ", "") + ".ttf"
        if (FONTS / f).exists():
            link(FONTS / f, hf / "fonts" / f)
            faces.append(f'@font-face{{font-family:"{fam}";src:url(fonts/{f});font-weight:100 900;}}')
    js, css, assets, body = [], [], set(), []
    counter = {"n": 0}

    def uid(b):
        counter["n"] += 1
        b.setdefault("id", f"b{counter['n']}")
        return f"{b['id']}".replace(".", "_")

    scenes = P.d["scenes"]
    for k, s in enumerate(scenes):
        prev_out = scenes[k - 1].get("out", st.get("transition", "slide")) if k else "cut"
        d_in = TD.get(prev_out, 0.5)
        d_out = TD.get(s.get("out", st.get("transition", "slide")), 0.5) if k + 1 < len(scenes) else 0
        a, z = max(0.0, s["_t0"] - d_in / 2), s["_t1"] + d_out / 2
        c = B.Ctx(P, s, uid, js, css, assets)
        inner = bg_html(c, s, st)
        if s.get("renderer", "html") != "html":  # pre-rendered clip (Blender, three.js, engines, Manim, footage)
            clip = s.get("clip") or f"clips/{s['id']}.mp4"
            assets.add("__clip__" + clip)
            inner += (f'<video id="v_{s["id"]}" class="clip layer full" muted src="{clip}" data-start="{a:.3f}" data-duration="{z - a:.3f}" '
                      f'data-media-start="{s.get("clip_from", 0)}"></video>')
        cam = s.get("cam") or {"from": [0, 0, 1.0], "to": [0, 0, 1.06]}
        blk_html = []
        for b in s.get("blocks", []):
            fnc = B.TYPES.get(b["type"])
            if not fnc:
                P.warn.append(f"scene {s['id']}: unknown block type {b['type']}"); continue
            blk_html.append(fnc(c, b))
        js.append(f'S.camera(tl,"#cam_{s["id"]}",{json.dumps(cam["from"])},{json.dumps(cam["to"])},{a:.3f},{z:.3f});')
        # wrapper is untimed (HyperFrames rule: a timed <video> must not sit inside a timed element); GSAP shows/hides it
        js.append(f'tl.set("#sc_{s["id"]}",{{autoAlpha:0}},0);tl.set("#sc_{s["id"]}",{{autoAlpha:1}},{a:.3f});tl.set("#sc_{s["id"]}",{{autoAlpha:0}},{z:.3f});')
        body.append(f'<div class="scene" id="sc_{s["id"]}" style="z-index:{10 + k};visibility:hidden">'
                    f'{inner}<div class="cam" id="cam_{s["id"]}">{"".join(blk_html)}</div>'
                    f'<div class="overlay tex-{(s.get("bg") or {}).get("texture", st.get("texture", "none"))}"></div></div>')
        if k:
            kind = "zoom" if prev_out == "pop" else prev_out
            js.append(f'S.transition(tl,"{kind}","#sc_{scenes[k - 1]["id"]}","#sc_{s["id"]}",{s["_t0"] - d_in / 2:.3f},{d_in:.3f});')
    cap_style = P.d.get("captions", {}).get("style", "auto")
    cap_style = st.get("captions", "plain") if cap_style == "auto" else cap_style
    cap_html, cap_js, cap_css = CAP.build(P, cap_style, col["accent"])
    js += cap_js
    # media into the HyperFrames folder
    for a in assets:
        if a.startswith("__clip__"):
            src = P.p(a[8:])
            if src.exists():
                link(src, hf / a[8:])
            else:
                P.warn.append(f"missing clip {a[8:]} (render it first)")
            continue
        src = P.p("assets", a)
        if src.exists():
            link(src, hf / "assets" / a)
        else:
            P.warn.append(f"missing asset {a}")
    audio = ""
    for f in ("mix.wav", "voice.wav"):
        if P.p("audio", f).exists():
            link(P.p("audio", f), hf / "audio" / f)
            audio = f'<audio id="mix" src="audio/{f}" data-start="0" data-duration="{P.end:.3f}" data-volume="1"></audio>'
            break
    U = min(P.w, P.h) / 1080
    root_css = f"""
{"".join(faces)}
:root{{--bg:{col['bg']};--ink:{col['ink']};--accent:{col['accent']};--accent2:{col['accent2']};--marker:{col['marker']};
--land:{col['land']};--sea:{col['sea']};--card:{col['card']};--font-display:"{fn['display']}";--font-body:"{fn['body']}";
--font-serif:"{fn['serif']}";--font-mono:"{fn['mono']}";--font-hand:"{fn['hand']}";--font-caption:"{fn['caption']}";
--font-indic:{",".join(f'"{x}"' for x in INDIC)};}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{P.w}px;height:{P.h}px;overflow:hidden;background:#000}}
#root{{position:relative;width:{P.w}px;height:{P.h}px;overflow:hidden;color:var(--ink);font-family:var(--font-body),var(--font-indic)}}
.clip{{position:absolute;inset:0}} .scene{{position:absolute;inset:0;overflow:hidden}} .cam{{position:absolute;inset:0}}
.bg{{position:absolute;inset:0;overflow:hidden}} .layer{{position:absolute;inset:-4%;width:108%;height:108%;object-fit:cover}}
.bg .layer.l0,.bg .layer.l1,.bg .layer.l2{{filter:grayscale(1) contrast(.72) brightness(.46);opacity:.9}}
.bg .layer.l1{{mix-blend-mode:screen;opacity:.35}} .bg .layer.l2{{mix-blend-mode:lighten;opacity:.25}}
.bg .full.dark{{filter:brightness(.45) saturate(.6)}} .bg .full.bw{{filter:grayscale(1) contrast(1.1)}} .bg.dim::after{{content:"";position:absolute;inset:0;background:rgba(0,0,0,.45)}}
.overlay{{position:absolute;inset:0;pointer-events:none;z-index:800}}
.overlay.tex-paper,.overlay.tex-grain,.overlay.tex-film,.overlay.tex-dark{{background:url(vendor/grain.png);opacity:.55;mix-blend-mode:overlay}}
.overlay.tex-dust{{background:url(vendor/dust.png) center/cover,url(vendor/grain.png);opacity:.5}}
.overlay.tex-paper::after,.overlay.tex-film::after,.overlay.tex-dark::after,.overlay.tex-dust::after{{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at center,transparent 55%,rgba(0,0,0,.45))}}
.bg.tex-grid{{background-image:linear-gradient(rgba(255,255,255,.08) 2px,transparent 2px),linear-gradient(90deg,rgba(255,255,255,.08) 2px,transparent 2px)!important;background-size:{60 * U:.0f}px {60 * U:.0f}px!important;background-color:var(--bg)!important}}
.bg.tex-paper{{background:var(--bg)}}
.blk{{position:absolute;}}
.f-display{{font-family:var(--font-display),var(--font-indic);font-weight:800}} .f-body{{font-family:var(--font-body),var(--font-indic)}}
.f-serif{{font-family:var(--font-serif),var(--font-indic)}} .f-mono{{font-family:var(--font-mono),var(--font-indic)}} .f-hand{{font-family:var(--font-hand),var(--font-indic)}}
.title{{text-align:center;line-height:1.02;letter-spacing:-.01em;text-shadow:0 4px 22px rgba(0,0,0,.35)}} .text{{text-align:center;line-height:1.25}} .boxed{{background:var(--accent);color:#111;padding:.15em .4em;text-shadow:none;border-radius:.12em}}
.em{{color:var(--accent)}} .kinetic{{text-align:center;line-height:1.08}} .kinetic .w{{display:inline-block}} .kinetic .big{{font-size:1.35em}} .kinetic .ghost{{position:absolute;inset:0;opacity:.13}} .kinetic .live{{position:relative}} .kinetic .g.big,.kinetic .ghost .big{{font-size:1.35em}}
.image .imwrap{{width:100%;aspect-ratio:auto;overflow:hidden;position:relative}} .image img,.image video{{display:block;width:100%;height:100%}}
.image .imwrap:not(.fixedh) img{{height:auto}}
.frame-print .imwrap{{border:{14 * U:.0f}px solid #f6f3ea;box-shadow:{10 * U:.0f}px {16 * U:.0f}px {30 * U:.0f}px rgba(0,0,0,.45)}}
.frame-polaroid{{background:#f6f3ea;padding:{14 * U:.0f}px {14 * U:.0f}px {64 * U:.0f}px;box-shadow:{10 * U:.0f}px {16 * U:.0f}px {30 * U:.0f}px rgba(0,0,0,.45)}}
.frame-polaroid .cap{{position:absolute;bottom:{12 * U:.0f}px;left:0;right:0;text-align:center;color:#222;font-size:{34 * U:.0f}px}}
.frame-torn{{filter:drop-shadow({6 * U:.0f}px {10 * U:.0f}px {14 * U:.0f}px rgba(0,0,0,.5))}}
.frame-round .imwrap{{border-radius:{28 * U:.0f}px;box-shadow:0 {20 * U:.0f}px {50 * U:.0f}px rgba(0,0,0,.4)}}
.treat-bw img{{filter:grayscale(1) contrast(1.15)}} .treat-sepia img{{filter:sepia(.75) contrast(1.05)}} .treat-dark img{{filter:brightness(.6)}}
.number{{text-align:center}} .number .num{{line-height:1;font-variant-numeric:tabular-nums}} .number .lab{{font-family:var(--font-body),var(--font-indic);font-weight:600;opacity:.9;margin-top:.2em}}
.chart svg{{width:100%;height:auto;max-height:{int(P.h * 0.62)}px;overflow:visible;display:block;margin:0 auto}} .chart .axl{{font:700 44px var(--font-body);fill:var(--ink);opacity:.85}} .chart .val{{font:800 52px var(--font-display);fill:var(--ink)}}
.chart .ctitle{{font:800 {54 * U:.0f}px var(--font-display);text-align:center;margin-bottom:.4em}}
.map svg{{width:100%;height:100%}} .map{{height:100%}} .map .land{{fill:var(--land);stroke:var(--sea);stroke-width:.6}}
.map .route{{fill:none;stroke:var(--accent);stroke-width:6;stroke-linecap:round;stroke-dasharray:1 0}}
.map .pin circle{{fill:var(--marker)}} .map .pin .ring{{fill:none;stroke:var(--marker);stroke-width:4}} .map .pin text{{font:800 34px var(--font-body);fill:var(--ink);paint-order:stroke;stroke:var(--bg);stroke-width:8px}}
.quote{{background:var(--card);color:#1b1a18;padding:1.1em 1.2em;line-height:1.45;box-shadow:0 {14 * U:.0f}px {34 * U:.0f}px rgba(0,0,0,.45)}}
.quote .hl{{background:linear-gradient(var(--accent),var(--accent)) no-repeat 0 70%/0% 100%;padding:0 .1em}} .quote .src{{font:600 .55em var(--font-body);opacity:.6;margin-top:.8em}}
.list{{list-style:none;line-height:1.35}} .list li{{margin:.35em 0;padding-left:1.1em;position:relative}} .list li::before{{content:"";position:absolute;left:0;top:.45em;width:.5em;height:.5em;background:var(--accent)}}
.lowerthird{{background:var(--accent);color:#111;padding:.5em .8em;border-left:{14 * U:.0f}px solid var(--ink)}} .lt1{{font-size:{54 * U:.0f}px}} .lt2{{font-size:{34 * U:.0f}px;opacity:.8}}
.compare{{display:flex;gap:4%;height:60%}} .compare .side{{flex:1;position:relative;overflow:hidden;border-radius:{16 * U:.0f}px;background:rgba(255,255,255,.06)}}
.compare img{{width:100%;height:100%;object-fit:cover}} .compare .slab{{position:absolute;bottom:0;left:0;right:0;padding:.4em;background:rgba(0,0,0,.6);font-size:{44 * U:.0f}px;text-align:center}}
.compare .ctext{{font-size:{70 * U:.0f}px;display:flex;height:100%;align-items:center;justify-content:center;text-align:center;padding:.4em}}
.compare .vs{{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);background:var(--accent);color:#111;font-size:{48 * U:.0f}px;padding:.2em .5em;border-radius:99px}}
.callout.ring{{aspect-ratio:1;border:{8 * U:.0f}px solid var(--accent);border-radius:50%;box-shadow:0 0 0 9999px rgba(0,0,0,.35)}}
.callout.box{{border:{7 * U:.0f}px solid var(--accent);border-radius:{12 * U:.0f}px}} .callout .clab{{position:absolute;top:105%;left:50%;transform:translateX(-50%);white-space:nowrap;background:var(--accent);color:#111;font-weight:800;font-size:{38 * U:.0f}px;padding:.15em .5em;border-radius:6px}}
.shape svg{{width:100%;height:100%;overflow:visible}}
.code{{background:#0d1117;color:#d6e2ff;border-radius:{16 * U:.0f}px;padding:0 0 .8em;box-shadow:0 {20 * U:.0f}px {50 * U:.0f}px rgba(0,0,0,.5)}} .code .bar{{padding:.5em .7em}} .code .bar i{{display:inline-block;width:.6em;height:.6em;border-radius:50%;background:#ff5f57;margin-right:.35em}}
.code pre{{padding:0 1em;white-space:pre-wrap;font-family:inherit;line-height:1.4}}
.timeline{{height:{360 * U:.0f}px}} .timeline svg{{position:absolute;top:50%;left:0;width:100%;height:{12 * U:.0f}px}} .timeline .tline{{stroke:var(--ink);stroke-width:6;fill:none}}
.timeline .tev{{position:absolute;top:0;height:100%;transform:translateX(-50%);display:flex;flex-direction:column;align-items:center;justify-content:space-between;width:{220 * U:.0f}px;text-align:center}}
.timeline .ty{{font-size:{54 * U:.0f}px;color:var(--accent)}} .timeline .tdot{{width:{30 * U:.0f}px;height:{30 * U:.0f}px;border-radius:50%;background:var(--accent)}} .timeline .tl{{font-size:{30 * U:.0f}px}}
#flash{{position:absolute;inset:0;background:#fff;opacity:0;z-index:950;pointer-events:none}}
{cap_css}
{"".join(css)}
"""
    page = f"""<!doctype html>
<html lang="{P.lang}"><head><meta charset="UTF-8"/><meta name="viewport" content="width={P.w}, height={P.h}"/>
<script src="vendor/gsap.min.js"></script><script src="vendor/studio.js"></script><style>{root_css}</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-duration="{P.end:.3f}" data-width="{P.w}" data-height="{P.h}" data-fps="{P.fps}">
{"".join(body)}
<div id="flash"></div>
{cap_html}
{audio}
</div>
<script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
window.__timelines["main"] = tl;
tl.seek(0);
</script></body></html>"""
    (hf / "index.html").write_text(page, encoding="utf-8")
    (hf / "hyperframes.json").write_text(json.dumps({"paths": {"assets": "assets"}, "media": {"autoProxy": True}}), encoding="utf-8")
    (hf / "meta.json").write_text(json.dumps({"id": P.dir.name, "name": P.d.get("title", P.dir.name)}), encoding="utf-8")
    P.p("renders").mkdir(exist_ok=True)
    if P.words:
        CAP.srt(P, P.p("renders", "captions.srt"))
    for w in dict.fromkeys(P.warn):
        print("  warning:", w)
    return P, hf


def hf_cmd(*args, cwd, capture=False):
    """Run the pinned HyperFrames CLI installed with the repo (node_modules at repo root)."""
    exe = ROOT / "node_modules" / ".bin" / ("hyperframes.cmd" if os.name == "nt" else "hyperframes")
    cmd = [str(exe)] if exe.exists() else [NPX, "--yes", "hyperframes@0.10.43"]
    env = dict(os.environ, HYPERFRAMES_SKIP_SKILLS="1", HYPERFRAMES_TELEMETRY_DISABLED="1", DO_NOT_TRACK="1")
    return subprocess.run(cmd + list(args), cwd=cwd, env=env, capture_output=capture, text=capture or None)


def render(proj, quality="looks", out=None, start=None, end=None):
    P, hf = build(proj)
    P.p("renders").mkdir(exist_ok=True)
    out = Path(out) if out else P.p("renders", "final.mp4")
    args = ["render", "-o", str(out), "--quality", quality, "--quiet", "--fps", str(P.fps)]
    if start is not None:
        args += ["--start", str(start)]
    if end is not None:
        args += ["--end", str(end)]
    r = hf_cmd(*args, cwd=hf)
    if r.returncode or not out.exists():
        sys.exit("HyperFrames render failed")
    print(out)
    return out


def snapshots(proj, times, out_png):
    """Stills at given seconds -> one contact sheet (style frames)."""
    import cv2, numpy as np
    P, hf = build(proj)
    snap = hf / "snapshots"
    if snap.exists():
        shutil.rmtree(snap)
    hf_cmd("snapshot", "--at", ",".join(f"{t:.2f}" for t in times), "-o", str(snap), "--no-end", "--keep", cwd=hf)
    import re as _re
    files = sorted(snap.glob("at-*.png"), key=lambda f: float(_re.sub(r"[^\d.]", "", f.stem.replace("at-", ""))))
    ims = []
    for f, t in zip(files, times):
        im = cv2.imread(str(f))
        if im is None:
            continue
        s = 360 / max(im.shape[:2])
        im = cv2.resize(im, (int(im.shape[1] * s), int(im.shape[0] * s)), interpolation=cv2.INTER_AREA)
        cv2.putText(im, f"{t:.1f}s", (8, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 215, 255), 2, cv2.LINE_AA)
        ims.append(im)
    if not ims:
        sys.exit("no snapshots were written")
    cols = min(5, len(ims)); h, w = ims[0].shape[:2]
    rows = (len(ims) + cols - 1) // cols
    sheet = np.full((rows * (h + 6), cols * (w + 6), 3), 18, np.uint8)
    for k, im in enumerate(ims):
        y, x = (k // cols) * (h + 6), (k % cols) * (w + 6)
        sheet[y:y + im.shape[0], x:x + im.shape[1]] = im
    cv2.imwrite(str(out_png), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(out_png)
    return out_png
