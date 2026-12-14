#!/usr/bin/env python3
"""Image research for yt-viral-shorts.

  search  "query" [--src commons,openverse,loc,nasa] [--n 8]  -> candidates + contact sheet
  news    "query" [--years 1912-1913] [--n 6]                 -> Chronicling America newspaper pages
  get     ID|URL --name NAME [--credit ..] [--license ..] [--page ..]  -> assets/NAME.jpg + credits.json
  cut     NAME [--model u2net]                                -> assets/NAME.cut.png (AI background removal)
  credits                                                     -> CREDITS.md from credits.json
All files live in the project folder given by --proj (default .).
"""
import argparse, json, os, re, sys, io, html, urllib.parse, urllib.request
from pathlib import Path

UA = "yt-viral-shorts/1.0 (https://claude.ai; personal research tool) Python-urllib"  # Wikimedia asks for a descriptive UA with a contact URL
OK_LIC = re.compile(r"(public domain|pd|cc0|cc[- ]by|no known|usgov|nasa)", re.I)  # assumption: CC BY / BY-SA / PD / CC0 allowed; NC and ND flagged, not dropped


def fetch(url, binary=False, timeout=40, tries=4):
    """Polite fetch: one UA, waits and retries when a server says 429/503 (honours Retry-After)."""
    import time, urllib.error
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            return data if binary else json.loads(data.decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or k == tries - 1:
                raise
            wait = min(60, int(e.headers.get("Retry-After") or 0) or 5 * 2 ** k)
            print(f"  server busy ({e.code}), waiting {wait}s", file=sys.stderr)
            time.sleep(wait)


def strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


# ---------- sources ----------
def commons(q, n):
    u = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6"
         f"&gsrlimit={n}&gsrsearch={urllib.parse.quote(q)}&prop=imageinfo&iiprop=url|size|extmetadata|mime&iiurlwidth=1600")
    out = []
    for p in (fetch(u).get("query", {}).get("pages", {}) or {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        if not ii.get("mime", "").startswith("image/") or ii.get("mime") == "image/svg+xml" and False:
            continue
        m = ii.get("extmetadata", {})
        out.append(dict(src="commons", title=p["title"].replace("File:", ""), url=ii.get("thumburl") or ii.get("url"),
                        thumb=ii.get("thumburl"), w=ii.get("width"), h=ii.get("height"),
                        license=strip(m.get("LicenseShortName", {}).get("value")),
                        author=re.sub(r"^(.+?)\\1$", r"\\1", strip(m.get("Artist", {}).get("value")))[:120],
                        page=ii.get("descriptionurl"), date=strip(m.get("DateTimeOriginal", {}).get("value"))[:40]))
    return out


def openverse(q, n):
    d = fetch(f"https://api.openverse.org/v1/images/?q={urllib.parse.quote(q)}&page_size={n}")
    return [dict(src="openverse", title=r.get("title") or "", url=r.get("url"), thumb=r.get("thumbnail") or r.get("url"),
                 w=r.get("width"), h=r.get("height"),
                 license=f"CC {r.get('license','').upper()} {r.get('license_version') or ''}".replace("CC PDM", "Public Domain Mark").replace("CC CC0", "CC0").strip(),
                 author=r.get("creator") or "", page=r.get("foreign_landing_url"), date="") for r in d.get("results", [])]


def loc(q, n):
    d = fetch(f"https://www.loc.gov/photos/?q={urllib.parse.quote(q)}&fo=json&c={n}")
    out = []
    for r in d.get("results", []):
        imgs = [i.split("#")[0] for i in r.get("image_url", [])]
        if not imgs:
            continue
        out.append(dict(src="loc", title=(r.get("title") or "")[:120], url=imgs[-1], thumb=imgs[0], w=None, h=None,
                        license="No known restrictions (verify on page)", author=", ".join(r.get("contributor", [])[:2]),
                        page=r.get("id") or r.get("url"), date=r.get("date") or ""))
    return out


def nasa(q, n):
    d = fetch(f"https://images-api.nasa.gov/search?q={urllib.parse.quote(q)}&media_type=image")
    out = []
    for it in d.get("collection", {}).get("items", [])[:n]:
        m = (it.get("data") or [{}])[0]
        t = (it.get("links") or [{}])[0].get("href", "")
        out.append(dict(src="nasa", title=m.get("title", ""), url=t.replace("~thumb", "~large"), thumb=t, w=None, h=None,
                        license="Public domain (NASA)", author=m.get("center", "NASA"),
                        page=f"https://images.nasa.gov/details/{m.get('nasa_id','')}", date=(m.get("date_created") or "")[:10]))
    return out


def news(q, years, n):
    a, b = (years.split("-") + [years])[:2] if years else ("", "")
    dates = f"&dates={a}/{b}" if a else ""
    d = fetch(f"https://www.loc.gov/collections/chronicling-america/?q={urllib.parse.quote(q)}{dates}&fo=json&c={n}&dl=page", timeout=90)
    out = []
    for r in d.get("results", []):
        imgs = [i.split("#")[0] for i in r.get("image_url", [])]
        if not imgs:
            continue
        out.append(dict(src="chronam", title=(r.get("title") or "")[:120], url=imgs[-1], thumb=imgs[0], w=None, h=None,
                        license="Public domain (Chronicling America, LoC)", author=(r.get("partof_title") or [""])[0] if isinstance(r.get("partof_title"), list) else "",
                        page=r.get("id") or r.get("url"), date=r.get("date") or ""))
    return out


def _stock(name):
    def f(q, n):
        from .stock import search
        return search(name, q, n)
    return f


SRC = dict(commons=commons, openverse=openverse, loc=loc, nasa=nasa, pexels=_stock("pexels"), pixabay=_stock("pixabay"),
           pexels_video=_stock("pexels_video"), pixabay_video=_stock("pixabay_video"))


# ---------- project helpers ----------
def P(args):
    p = Path(args.proj).resolve()
    (p / "research").mkdir(parents=True, exist_ok=True)
    (p / "assets").mkdir(parents=True, exist_ok=True)
    return p


def load(p, name, default):
    f = p / name
    return json.loads(f.read_text()) if f.exists() else default


def save(p, name, obj):
    (p / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False))


def contact_sheet(p, cands, tag):
    """Numbered thumbnail grid so Claude can LOOK before picking (Read the png)."""
    from PIL import Image, ImageDraw, ImageFont
    cols, cw, ch = 4, 300, 300
    rows = (len(cands) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cw, rows * (ch + 40)), (30, 30, 30))
    d = ImageDraw.Draw(sheet)
    for i, c in enumerate(cands):
        x, y = (i % cols) * cw, (i // cols) * (ch + 40)
        try:
            im = Image.open(io.BytesIO(fetch(c["thumb"], binary=True, timeout=25))).convert("RGB")
            im.thumbnail((cw - 8, ch - 8))
            sheet.paste(im, (x + (cw - im.width) // 2, y + (ch - im.height) // 2))
        except Exception as e:  # thumbnail failures are common; keep the slot
            d.text((x + 10, y + 10), f"thumb failed\n{type(e).__name__}", fill=(200, 80, 80))
        d.text((x + 6, y + ch + 2), f"{c['id']}  {c['src']}  {c['license'][:22]}", fill=(255, 220, 0))
        d.text((x + 6, y + ch + 18), c["title"][:44], fill=(220, 220, 220))
    out = p / "research" / f"sheet_{tag}.jpg"
    sheet.save(out, quality=85)
    return out


def cmd_search(args, news_mode=False):
    p = P(args)
    db = load(p, "research/candidates.json", {})
    cands = []
    if news_mode:
        try:
            cands = news(args.query, args.years, args.n)
        except Exception as e:
            print("news search failed:", e)
    else:
        for s in args.src.split(","):
            try:
                cands += SRC[s](args.query, args.n)
                __import__("time").sleep(1.0)  # space out calls to each archive
            except Exception as e:
                print(f"{s} failed: {type(e).__name__} {e}")
    base = len(db)
    for i, c in enumerate(cands):
        c["id"] = f"c{base + i + 1}"
        c["query"] = args.query
        c["ok"] = bool(OK_LIC.search(c["license"] or "")) and not re.search(r"\bNC\b|\bND\b", c["license"] or "")
        db[c["id"]] = c
    save(p, "research/candidates.json", db)
    tag = re.sub(r"\W+", "_", args.query)[:30]
    sheet = contact_sheet(p, cands, tag) if cands else None
    for c in cands:
        print(f"{c['id']:>5} [{c['src']}] {'OK ' if c['ok'] else 'CHK'} {c['license'][:28]:28} {c['title'][:60]}")
    print("sheet:", sheet)


def cmd_get(args):
    p = P(args)
    db = load(p, "research/candidates.json", {})
    cr = load(p, "credits.json", {})
    c = db.get(args.ref) if not args.ref.startswith("http") else None
    url = c["url"] if c else args.ref
    if (c or {}).get("kind") == "video" or re.search(r"\.(mp4|webm|mov)(\?|$)", url, re.I):
        out = p / "assets" / f"{args.name}.mp4"
        out.write_bytes(fetch(url, binary=True, timeout=300))
        cr[args.name] = dict(file=out.name, title=(c or {}).get("title", args.title or ""), author=args.credit or (c or {}).get("author", ""),
                             license=args.license or (c or {}).get("license", ""), source=args.page or (c or {}).get("page", url), url=url, kind="video")
        save(p, "credits.json", cr)
        print(f"{out}  video  credit: {cr[args.name]['author'][:50]} | {cr[args.name]['license']}")
        return
    data = fetch(url, binary=True, timeout=90)
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
    if max(im.size) > 2400:  # assumption: 2400 px is plenty for a 1080x1920 frame with push-ins
        im.thumbnail((2400, 2400))
    ext = "png" if im.mode == "RGBA" else "jpg"
    out = p / "assets" / f"{args.name}.{ext}"
    im.save(out, **({"quality": 92} if ext == "jpg" else {}))
    cr[args.name] = dict(file=out.name, title=(c or {}).get("title", args.title or ""), author=args.credit or (c or {}).get("author", ""),
                         license=args.license or (c or {}).get("license", ""), source=args.page or (c or {}).get("page", url), url=url,
                         kind=args.kind or ((c or {}).get("src") == "chronam" and "newspaper" or "photo"))
    save(p, "credits.json", cr)
    print(f"{out}  {im.size[0]}x{im.size[1]}  credit: {cr[args.name]['author'][:50]} | {cr[args.name]['license']}")


def cmd_cut(args):
    """AI cut-out with rembg; trims to the subject and keeps a soft alpha edge."""
    p = P(args)
    from rembg import remove, new_session
    from PIL import Image
    src = next((p / "assets").glob(f"{args.name}.*"))
    im = Image.open(src).convert("RGB")
    if max(im.size) < 900:  # assumption: small archive scans cut better when upscaled first
        k = 900 / max(im.size)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    soft = remove(im, session=new_session(args.model), only_mask=True)
    import numpy as np, cv2
    m = cv2.GaussianBlur(np.array(soft), (0, 0), 1.2)
    m = (m > args.thresh).astype(np.uint8)  # hard paper-cut edge; soft alpha looks like a ghost on paper
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    if n <= 1:
        sys.exit("cut-out found no subject; use the image as a framed print instead")
    big = st[1:, cv2.CC_STAT_AREA].max()
    keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 0.08 * big]  # drop crumbs
    m = np.isin(lab, keep).astype(np.uint8)
    ff = m.copy(); cv2.floodFill(ff, np.zeros((m.shape[0] + 2, m.shape[1] + 2), np.uint8), (0, 0), 1)
    m = m | (1 - ff)  # fill holes
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = (cv2.GaussianBlur(m * 255, (0, 0), 0.8))
    out = im.convert("RGBA"); out.putalpha(Image.fromarray(m))
    bb = Image.fromarray(m).point(lambda a: 255 if a > 128 else 0).getbbox()
    pad = 6
    out = out.crop((max(0, bb[0] - pad), max(0, bb[1] - pad), min(out.width, bb[2] + pad), min(out.height, bb[3] + pad)))
    dst = p / "assets" / f"{args.name}.cut.png"
    out.save(dst)
    a = (np.array(out.getchannel("A")) > 128).mean()
    print(f"{dst}  {out.size}  fill={a:.2f}  (fill < 0.15 usually means a bad cut - check the PNG)")


def audio_credits(p):
    """Music and voice lines from what `studio music` / `studio voice` recorded in project.json."""
    proj = load(p, "project.json", {})
    used = str((proj.get("music") or {}).get("used", ""))
    if used.startswith("stable-audio"):
        music = ["- Music: AI-generated for this video with Stable Audio 3 small (Stability AI Community Licence)."]
    elif used.startswith("minimax"):
        music = ["- Music: AI-generated music, MiniMax-Music3 (MiniMax-Music3 Community Licence). "
                 "Show \"MiniMax-Music3\" and disclose \"AI-generated music\"."]
    elif used == "library":
        lib = [c for c in load(p, "credits.json", {}).values() if c.get("kind") == "music"]
        music = [f"- Music: {c.get('title', 'track')} by {c.get('author', 'unknown')}. {c.get('license', '')}. {c.get('source', '')}"
                 for c in lib] or ["- Music: library tracks (see audio/music_cues.json)."]
    elif used in ("", "none"):
        music = [] if used == "none" else ["- Music: not recorded (run studio music)."]
    else:
        music = [f"- Music: {used}."]
    v = proj.get("voice") or {}
    eng, name = str(v.get("engine", "")), v.get("voice", "")
    if not eng:
        voice = ["- Voice: not recorded (run studio voice)."]
    elif eng.startswith("kokoro"):
        voice = [f"- Voice: AI narration, Kokoro TTS ({name})."]
    elif v.get("cloned"):
        voice = [f"- Voice: AI narration in a cloned voice (profile \"{name}\"), Maya 2 ({eng})."]
    else:
        voice = [f"- Voice: AI narration, Maya 2 built-in voice {name} ({eng}), no cloning."]
    return music + voice


def cmd_credits(args):
    p = P(args)
    cr = load(p, "credits.json", {})
    facts = load(p, "factsheet.json", {})
    L = ["# Credits & sources", "", "## Images", ""]
    for k, c in cr.items():
        if c.get("kind") == "music":
            continue  # listed under Audio
        au = re.sub(r"^(.+?)\1$", r"\1", (c.get("author") or "").strip()) or "unknown author"
        press = " (press photo: rights stay with the owner)" if re.search(r"press|editorial", c.get("license", ""), re.I) else ""
        L.append(f"- **{c.get('title') or k}** — {au}. {c.get('license')}{press}. {c.get('source')}")
    if facts.get("sources"):
        L += ["", "## Research sources", ""] + [f"- {s.get('title','')} — {s.get('url','')}" for s in facts["sources"]]
    L += ["", "## Audio", "", "- Sound effects: @fastmotion/sfx (CC0)."] + audio_credits(p) + [""]
    (p / "CREDITS.md").write_text("\n".join(L))
    print(p / "CREDITS.md")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="studio research")
    ap.add_argument("--proj", default=".")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("search"); s.add_argument("query"); s.add_argument("--src", default="commons,openverse,loc,nasa,pexels,pixabay"); s.add_argument("--n", type=int, default=6)
    s = sp.add_parser("news"); s.add_argument("query"); s.add_argument("--years", default=""); s.add_argument("--n", type=int, default=6)
    s = sp.add_parser("get"); s.add_argument("ref"); s.add_argument("--name", required=True)
    for k in ("credit", "license", "page", "title", "kind"):
        s.add_argument(f"--{k}")
    s = sp.add_parser("cut"); s.add_argument("name"); s.add_argument("--model", default="isnet-general-use"); s.add_argument("--thresh", type=int, default=110)
    sp.add_parser("credits")
    a = ap.parse_args(argv)
    {"search": cmd_search, "news": lambda a: cmd_search(a, True), "get": cmd_get, "cut": cmd_cut, "credits": cmd_credits}[a.cmd](a)


if __name__ == "__main__":
    main()
