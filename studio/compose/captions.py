"""Word-timed captions as HTML (the browser shapes every script: Latin, Devanagari, Telugu, Tamil...).

Styles: punch, karaoke, slide, terminal, sticker, focus, stack, vox, plain, bubbly, build, off.
  bubbly = big rounded white words, black outline, yellow emphasis (3D build-up explainers)
  build  = the sentence types itself out word by word, left-aligned ink text at the top (tech-brief)
Placement per scene: scene["caption"] = head | top | middle | bottom | off (default bottom, above the platform UI;
bubbly defaults to top, build to head).
"""
import html as H
import json, re

STYLES = ("punch", "karaoke", "slide", "terminal", "sticker", "focus", "stack", "vox", "plain", "bubbly", "build", "off")
MAXW = {"punch": 3, "sticker": 3, "stack": 6, "karaoke": 6, "slide": 6, "focus": 7, "terminal": 7, "vox": 8, "plain": 9, "bubbly": 6, "build": 16}
ZONES = {"portrait": {"head": 0.075, "top": 0.22, "middle": 0.5, "bottom": 0.70}, "landscape": {"head": 0.07, "top": 0.12, "middle": 0.5, "bottom": 0.86}}


def phrases(words, maxw, maxc=34, stops=r"[.,;:!?।]$", gap=0.35):
    out, cur = [], []
    for k, w in enumerate(words):
        cur.append(w)
        nxt = words[k + 1] if k + 1 < len(words) else None
        txt = " ".join(x["w"] for x in cur)
        if (nxt is None or nxt["line"] != w["line"] or len(cur) >= maxw or len(txt) > maxc
                or (re.search(stops, w["w"]) and len(cur) >= 2) or (nxt and nxt["s"] - w["e"] > gap)):
            out.append(cur); cur = []
    return out


def build(P, style, accent="var(--accent)"):
    if style in ("off", None):
        return "", [], ""
    portrait = P.h > P.w
    Z = ZONES["portrait" if portrait else "landscape"]
    U = min(P.w, P.h) / 1080
    scenes = P.d.get("scenes", [])

    def zone(t):
        for s in scenes:
            if s["_t0"] <= t < s["_t1"]:
                return s.get("caption", default_zone)
        return default_zone

    if style == "build":  # the build style is the sentence at the top: one sentence per card, split only when long
        default_zone = "head"
        ph = phrases(P.words, 18, 95, r"[.!?।]$", 0.9)
    else:
        default_zone = "top" if style == "bubbly" else "bottom"
        ph = phrases(P.words, MAXW.get(style, 6))
    html, js = [], []
    for k, p in enumerate(ph):
        t0 = p[0]["s"] - 0.03
        t1 = ph[k + 1][0]["s"] - 0.03 if k + 1 < len(ph) and ph[k + 1][0]["s"] - p[-1]["e"] < 0.6 else p[-1]["e"] + 0.25
        z = zone(t0)
        if z == "off":
            continue
        y = Z.get(z, Z["bottom"])
        words = []
        for j, w in enumerate(p):
            raw = w["w"].replace("*", "")
            em = w["w"].startswith("*") or (style in ("punch", "sticker", "bubbly") and len(re.sub(r"\W", "", raw)) >= 7)
            words.append(f'<span class="cw{" cem" if em else ""}" id="cw{k}_{j}">{H.escape(raw)}</span>')
        html.append(f'<div class="cap cap-{style}" id="cp{k}" style="top:{y * 100:.1f}%">{" ".join(words)}</div>')
        js.append(f'tl.set("#cp{k}",{{autoAlpha:1}},{t0:.3f});tl.set("#cp{k}",{{autoAlpha:0}},{t1:.3f});')
        if style == "punch":
            js.append(f'tl.fromTo("#cp{k}",{{scale:0.6}},{{scale:1,duration:0.18,ease:"back.out(3)"}},{t0:.3f});')
        elif style == "sticker":
            js.append(f'tl.fromTo("#cp{k}",{{scale:1.5,rotation:{-4 if k % 2 else 3}}},{{scale:1,rotation:{-2 if k % 2 else 2},duration:0.16,ease:"power4.out"}},{t0:.3f});')
        elif style == "bubbly":
            js.append(f'tl.fromTo("#cp{k}",{{scale:0.7,y:20}},{{scale:1,y:0,duration:0.22,ease:"back.out(2.6)"}},{t0:.3f});')
        elif style == "stack":
            js.append(f'tl.fromTo("#cp{k}",{{y:40,opacity:0}},{{y:0,opacity:1,duration:0.2}},{t0:.3f});')
        for j, w in enumerate(p):
            ws = w["s"] - 0.03
            if style == "karaoke":
                js.append(f'tl.to("#cw{k}_{j}",{{color:"{accent}",duration:0.08}},{ws:.3f});')
            elif style == "slide":
                js.append(f'tl.fromTo("#cw{k}_{j}",{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.18}},{ws:.3f});')
            elif style == "focus":
                js.append(f'tl.fromTo("#cw{k}_{j}",{{opacity:0.3}},{{opacity:1,duration:0.1}},{ws:.3f});')
                js.append(f'tl.to("#cw{k}_{j}",{{opacity:0.3,duration:0.15}},{w["e"]:.3f});')
            elif style == "build":
                js.append(f'tl.fromTo("#cw{k}_{j}",{{opacity:0,y:12}},{{opacity:1,y:0,duration:0.12}},{ws:.3f});')
            elif style == "terminal":
                js.append(f'tl.fromTo("#cw{k}_{j}",{{opacity:0}},{{opacity:1,duration:0.01}},{ws:.3f});')
    css = f"""
#captions{{position:absolute;inset:0;pointer-events:none;z-index:900}}
.cap{{position:absolute;left:8%;right:8%;transform:translateY(-50%);text-align:center;visibility:hidden;line-height:1.12;
  font-family:var(--font-caption),var(--font-indic);}}
.cap-punch{{font-size:{86 * U:.0f}px;font-weight:900;text-transform:uppercase;color:#fff;
  -webkit-text-stroke:{8 * U:.0f}px #000;paint-order:stroke fill;letter-spacing:-0.01em}}
.cap-punch .cem{{color:{accent}}}
.cap-karaoke{{font-size:{62 * U:.0f}px;font-weight:800;color:#fff;-webkit-text-stroke:{6 * U:.0f}px rgba(0,0,0,.85);paint-order:stroke fill}}
.cap-slide{{font-size:{60 * U:.0f}px;font-weight:800;color:#fff;text-shadow:0 {4 * U:.0f}px {18 * U:.0f}px rgba(0,0,0,.8)}}
.cap-slide .cw{{display:inline-block}}
.cap-terminal{{font-family:var(--font-mono),var(--font-indic);font-size:{46 * U:.0f}px;color:#7CFFA0;background:rgba(5,10,8,.86);
  padding:{14 * U:.0f}px {22 * U:.0f}px;border-radius:{10 * U:.0f}px;left:10%;right:10%}}
.cap-terminal::before{{content:"> ";color:{accent}}}
.cap-sticker{{font-size:{74 * U:.0f}px;font-weight:900;color:#111;left:auto;right:auto;width:max-content;max-width:80%;
  margin-left:50%;translate:-50% 0;background:#fff;padding:{8 * U:.0f}px {26 * U:.0f}px;border-radius:{16 * U:.0f}px;
  box-shadow:0 {10 * U:.0f}px 0 rgba(0,0,0,.35);text-transform:uppercase}}
.cap-sticker .cem{{color:{accent}}}
.cap-focus{{font-family:var(--font-serif),var(--font-indic);font-size:{64 * U:.0f}px;color:#fff;text-shadow:0 0 {24 * U:.0f}px rgba(0,0,0,.9)}}
.cap-focus .cw{{opacity:.3}}
.cap-stack{{font-size:{70 * U:.0f}px;font-weight:900;color:#fff;-webkit-text-stroke:{6 * U:.0f}px #000;paint-order:stroke fill}}
.cap-stack .cw:first-child{{display:block;font-size:.6em;color:{accent}}}
.cap-vox{{font-family:var(--font-body),var(--font-indic);font-size:{38 * U:.0f}px;font-weight:600;color:#f4f3ef;left:auto;right:auto;
  width:max-content;max-width:84%;margin-left:50%;translate:-50% 0;background:rgba(14,14,16,.82);padding:{10 * U:.0f}px {20 * U:.0f}px;border-radius:{4 * U:.0f}px}}
.cap-bubbly{{font-family:"Fredoka",var(--font-indic);font-weight:700;font-size:{84 * U:.0f}px;color:#fff;line-height:1.05;
  -webkit-text-stroke:{10 * U:.0f}px #111;paint-order:stroke fill;text-shadow:0 {8 * U:.0f}px 0 rgba(0,0,0,.35)}}
.cap-bubbly .cem{{color:#ffd23f}}
.cap-build{{font-family:var(--font-body),var(--font-indic);font-weight:800;font-size:{62 * U:.0f}px;color:var(--ink);text-align:left;
  left:7%;right:7%;transform:none;line-height:1.18;letter-spacing:-0.01em}}
.cap-build .cw{{display:inline-block;opacity:0}} .cap-build .cem{{color:var(--accent)}}
.cap-plain{{font-family:var(--font-body),var(--font-indic);font-size:{44 * U:.0f}px;font-weight:600;color:#fff;left:auto;right:auto;
  width:max-content;max-width:86%;margin-left:50%;translate:-50% 0;background:rgba(0,0,0,.66);padding:{8 * U:.0f}px {18 * U:.0f}px;border-radius:{8 * U:.0f}px}}
"""
    return f'<div id="captions" class="clip" data-start="0" data-duration="{P.end:.3f}">{"".join(html)}</div>', js, css


def srt(P, path):
    """Plain subtitle file for YouTube upload (any language)."""
    def ts(t):
        h, r = divmod(max(0, t), 3600); m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"
    rows = []
    for k, p in enumerate(phrases(P.words, 9, 42)):
        rows.append(f"{k + 1}\n{ts(p[0]['s'])} --> {ts(p[-1]['e'] + 0.2)}\n{' '.join(w['w'].replace('*', '') for w in p)}\n")
    path.write_text("\n".join(rows), encoding="utf-8")
