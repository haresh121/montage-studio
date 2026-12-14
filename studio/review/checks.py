"""Checks before and after rendering.

lint         timeline: words not heard, dead air (> 3.5 s with nothing new), missing assets/clips, scene lengths
styleframes  one still per scene (approval gate)
review       final.mp4: size/fps/duration, black or frozen stretches, loudness and peaks, HyperFrames layout/contrast
             check, music changes landing on scene cuts, contact sheet -> renders/review.md
thumbnail    a frame, dimmed, with a big headline (browser-rendered, so every script shapes correctly)
"""
import json, re, subprocess, shutil, sys
from pathlib import Path

from ..project import Project
from ..compose import hyperframes as HF


def _events(P, s):
    ev = [s["_t0"]]
    for b in s.get("blocks", []):
        t = P.when(b.get("at"), s["_t0"], s["_t1"], b.get("id", b["type"]))
        ev.append(t)
        if b["type"] == "kinetic":  # every spoken word is a new beat
            li = b.get("line", s.get("line", 0))
            ev += [w["s"] for w in P.words if w["line"] == li and s["_t0"] <= w["s"] < s["_t1"]]
        if b["type"] in ("chart", "map", "timeline", "number"):  # drawing / counting is motion while it lasts
            d = b.get("draw", b.get("dur", b.get("count", 1.0))) or 1.0
            ev += [t + d * k / 3 for k in range(1, 4)]
        if b["type"] == "map" and b.get("route"):
            r0 = P.when(b["route"].get("at"), s["_t0"], s["_t1"], "route"); rd = b["route"].get("dur", 2)
            ev += [r0 + k for k in range(int(rd) + 1)]
        for k in ("items", "events", "pins", "highlight"):
            for x in b.get(k, []) or []:
                if isinstance(x, dict) and x.get("at"):
                    ev.append(P.when(x["at"], s["_t0"], s["_t1"], "sub"))
        if b["type"] == "race":  # bars fill and timers count until the slowest finishes
            slow = max(x["secs"] for x in b["items"]); d = slow * b.get("speed", 2.4 / slow)
            ev += [t + 0.3 + d * k / 4 for k in range(1, 5)]
        if b["type"] in ("fly", "cursor", "gauge", "readout"):
            ev.append(t + b.get("dur", b.get("count", 0.8)))
        if b["type"] == "icon" and b.get("float", True):  # icons bob the whole time they are on screen
            ev += [t + 1.1 * k for k in range(1, int((s["_t1"] - t) / 1.1) + 1)]
        for k in ("row_at", "to"):
            for x in b.get(k, []) or []:
                ev.append(P.when(x["at"] if isinstance(x, dict) else x, s["_t0"], s["_t1"], "sub"))
        for at in b.get("ats", []) or []:
            if at:
                ev.append(P.when(at, s["_t0"], s["_t1"], "sub"))
    if s.get("renderer", "html") != "html":
        ev += [s["_t0"] + k * 2.0 for k in range(int(s["_dur"] / 2) + 1)]  # rendered clips carry their own motion
    return sorted(ev + [s["_t1"]])


def lint(proj):
    P = Project(proj)
    print(f"{P.d.get('title')}  {P.w}x{P.h}  {P.end:.1f}s  timing={'estimated' if P.estimated else 'from voice'}  "
          f"{len(P.d['scenes'])} scenes")
    for s in P.d["scenes"]:
        ev = _events(P, s)
        gap = max((b - a, a) for a, b in zip(ev, ev[1:]))
        r = s.get("renderer", "html")
        print(f"  [{s['id']}] {s['_t0']:6.2f}-{s['_t1']:6.2f}s ({s['_dur']:.1f}s) {r:8} mood={s.get('mood', '-'):10} "
              f"out={s.get('out', 'style')} blocks={len(s.get('blocks', []))}")
        if gap[0] > 3.5:
            P.warn.append(f"scene {s['id']}: {gap[0]:.1f}s with nothing new from {gap[1]:.1f}s (add a beat: constant motion)")
        if s["_dur"] > 9:
            P.warn.append(f"scene {s['id']} lasts {s['_dur']:.1f}s - split it or move the camera")
        if r != "html" and not P.p(s.get("clip") or f"clips/{s['id']}.mp4").exists():
            P.warn.append(f"scene {s['id']}: clip not rendered yet (studio clips)")
        cst = P.d.get("captions", {}).get("style") or (HF.style(P.d.get("style", "editorial-dark")).get("captions"))
        zdef = {"build": "head", "bubbly": "top"}.get(cst, "bottom")
        if P.h > P.w and s.get("caption", zdef) == "bottom" and cst != "off":
            low = [b.get("id", b["type"]) for b in s.get("blocks", []) if b["type"] not in ("map", "video", "box") and b.get("y", 0.5) > 0.6]
            if low:
                P.warn.append(f"scene {s['id']}: {', '.join(low)} sit low (y > 0.6) where captions go - move up or set caption top/off")
        for b in s.get("blocks", []):
            for k in ("src",):
                if b.get(k) and not P.p("assets", b[k]).exists() and not list(P.p("assets").glob(b[k] + ".*")):
                    P.warn.append(f"scene {s['id']}: asset '{b[k]}' missing")
    print("WARNINGS:" if P.warn else "no warnings")
    for w in dict.fromkeys(P.warn):
        print("  -", w)
    return P.warn


def styleframes(proj):
    P = Project(proj)
    times = []
    for s in P.d["scenes"]:
        ev = _events(P, s)[:-1]
        times.append(round(min(s["_t1"] - 0.25, max(ev) + 0.7), 2))
    return HF.snapshots(proj, times, P.p("styleframes.jpg"))


def _ff(args):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats"] + args, capture_output=True, text=True).stderr


def review(proj):
    P = Project(proj)
    f = P.p("renders", "final.mp4")
    if not f.exists():
        raise SystemExit("render first (studio render)")
    rep, bad = [f"# Review: {P.d.get('title')}", ""], 0
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration",
                                    "-of", "json", str(f)], capture_output=True, text=True).stdout)
    v = next(s for s in pr["streams"] if s["codec_type"] == "video")
    dur = float(pr["format"]["duration"])
    ok = v["width"] == P.w and v["height"] == P.h and abs(dur - P.end) < 0.6
    rep.append(f"- {'OK ' if ok else 'FIX'} video {v['width']}x{v['height']} @ {v['r_frame_rate']}, {dur:.1f}s (expected {P.w}x{P.h}, {P.end:.1f}s), "
               f"audio {'yes' if any(s['codec_type'] == 'audio' for s in pr['streams']) else 'MISSING'}")
    bad += not ok
    e = _ff(["-i", str(f), "-vf", "blackdetect=d=0.4:pix_th=0.06,freezedetect=n=0.002:d=3", "-an", "-f", "null", "-"])
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", e)
    freezes = re.findall(r"freeze_start: ([\d.]+)", e)
    rep.append(f"- {'OK ' if not blacks else 'FIX'} black stretches: {', '.join(f'{float(a):.1f}-{float(b):.1f}s' for a, b in blacks) or 'none'}")
    rep.append(f"- {'OK ' if not freezes else 'FIX'} frozen 3 s+: {', '.join(f'{float(a):.1f}s' for a in freezes) or 'none'}")
    bad += bool(blacks) + bool(freezes)
    a = _ff(["-i", str(f), "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"])
    try:
        I = float(a[a.rindex("I:"):].split()[1]); tp = float(a[a.rindex("Peak:"):].split()[1])
        ok = abs(I + 14) <= 1.0 and tp <= -1.0
        rep.append(f"- {'OK ' if ok else 'FIX'} loudness {I:.1f} LUFS (target -14), true peak {tp:.1f} dBTP (max -1)"); bad += not ok
    except ValueError:
        rep.append("- FIX no audio loudness measured"); bad += 1
    mc = P.p("audio", "music_cues.json")
    if mc.exists():
        cuts = [s["_t0"] for s in P.d["scenes"]]
        offs = [min(abs(c["t"] - x) for x in cuts) for c in json.loads(mc.read_text())["cues"]]
        ok = all(o < 0.3 for o in offs)
        rep.append(f"- {'OK ' if ok else 'FIX'} music changes on scene cuts: worst {max(offs):.2f}s off"); bad += not ok
    r = HF.hf_cmd("check", "--json", cwd=P.p("hf"), capture=True)
    try:
        j = json.loads(r.stdout[r.stdout.index("{"):])
        errs, warns = [], []
        cuts = [s["_t0"] for s in P.d["scenes"][1:]]
        moving = 0
        for sec in ("lint", "runtime", "layout", "contrast", "craft", "audio", "motion"):
            for x in (j.get(sec) or {}).get("findings", []):
                tt = x.get("time")
                if sec == "layout" and isinstance(tt, (int, float)) and any(c <= tt <= c + 0.6 for c in cuts):
                    moving += 1; continue  # two scenes overlap only while the transition moves them: not a layout bug
                (errs if x.get("severity") == "error" else warns).append((sec, x))
        rep.append(f"- {'OK ' if not errs else 'FIX'} HyperFrames check: {len(errs)} errors, {len(warns)} warnings "
                   f"(layout/overlap, contrast, reading time, lint)" + (f"; {moving} overlaps during transitions ignored" if moving else ""))
        for sec, x in errs[:6] + [w for w in warns if w[0] in ("contrast", "craft") or "overlap" in w[1].get("code", "")][:8]:
            where = f" at {x['time']:.1f}s" if isinstance(x.get("time"), (int, float)) else ""
            what = f" \"{x['text'][:40]}\"" if x.get("text") else ""
            rep.append(f"  - [{sec}]{where}{what} {x.get('message', x.get('code'))[:140]}")
        bad += bool(errs)
    except Exception:
        rep.append("- ?   HyperFrames check output not readable (run `npx hyperframes check` in hf/)")
    sheet = P.p("renders", "contact.jpg")
    n = 10
    _ff(["-y", "-i", str(f), "-vf", f"fps={n / max(1, dur):.4f},scale=216:-1,tile={n}x1", "-frames:v", "1", str(sheet)])
    rep += ["", f"Contact sheet: renders/contact.jpg ({n} frames). Look at it before handing over.",
            "", f"**{'All checks passed' if not bad else f'{bad} thing(s) to fix'}**"]
    P.p("renders", "review.md").write_text("\n".join(rep), encoding="utf-8")
    print("\n".join(rep))
    return bad


def thumbnail(proj, text, at=None, bg=None):
    """Headline over a blurred background. The background is the frame at `at` with every block and caption
    hidden (so the video's own titles don't ghost through the blur), or the asset named by `bg`."""
    P, hf = HF.build(proj)
    if bg:
        src = P.p("assets", bg)
        if not src.exists():
            hit = sorted(p for p in P.p("assets").glob(bg + ".*") if not p.name.endswith(".cut.png"))
            if not hit:
                sys.exit(f"thumb: no asset '{bg}' in {P.p('assets')}")
            src = hit[0]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf",
                        f"scale={P.w}:{P.h}:force_original_aspect_ratio=increase,crop={P.w}:{P.h}", "-frames:v", "1",
                        str(hf / "thumb_bg.png")], check=True)
    else:
        at = at if at is not None else min(P.end - 0.5, P.d["scenes"][0]["_t1"] - 0.3)
        page = (hf / "index.html").read_text(encoding="utf-8")
        hide = "<style>.blk,.cap{visibility:hidden!important}</style>"
        (hf / "thumb_src.html").write_text(page.replace("</head>", hide + "</head>", 1), encoding="utf-8")
        snap = hf / "thumbsnap"
        if snap.exists():
            shutil.rmtree(snap)
        HF.hf_cmd("snapshot", "thumb_src.html", "--at", f"{at:.2f}", "-o", str(snap), "--no-end", "--keep", cwd=hf)
        shutil.copy2(next(snap.glob("*.png")), hf / "thumb_bg.png")
    st = HF.style(P.d.get("style", "editorial-dark"))
    U = min(P.w, P.h) / 1080
    page = (hf / "index.html").read_text(encoding="utf-8")
    head = page[:page.index("<body>")]
    headline = re.sub(r"[*]([^*]+)[*]", r'<span style="color:var(--accent)">\1</span>', text)
    body = f"""<body><div id="root" data-composition-id="thumb" data-start="0" data-duration="1" data-width="{P.w}" data-height="{P.h}">
<img src="thumb_bg.png" style="position:absolute;inset:0;width:100%;height:100%;filter:blur({6 * U:.0f}px) brightness(.42)"/>
<div style="position:absolute;left:7%;right:7%;top:46%;transform:translateY(-50%);text-align:center;color:#fff;
 font-family:var(--font-display),var(--font-indic);font-weight:900;font-size:{140 * U:.0f}px;line-height:1.02;text-transform:uppercase;
 text-shadow:0 {10 * U:.0f}px {30 * U:.0f}px rgba(0,0,0,.6)">{headline}</div>
<div style="position:absolute;left:38%;right:38%;top:66%;height:{16 * U:.0f}px;background:var(--accent)"></div>
</div><script>window.__timelines=window.__timelines||{{}};window.__timelines["thumb"]=gsap.timeline({{paused:true}});</script></body></html>"""
    (hf / "thumb.html").write_text(head + body, encoding="utf-8")
    snap2 = hf / "thumbsnap2"
    if snap2.exists():
        shutil.rmtree(snap2)
    HF.hf_cmd("snapshot", "thumb.html", "--at", "0.5", "-o", str(snap2), "--no-end", "--keep", cwd=hf)
    png = next(snap2.glob("*.png"))
    out = P.p("renders", "thumbnail.jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png), "-q:v", "2", str(out)], check=True)
    print(out)
    return out
