"""Free music from Openverse (Jamendo, ccMixter, Freesound, Wikimedia...): CC0 / CC BY / CC BY-SA only, credited."""
import json, re, urllib.parse, urllib.request
from pathlib import Path

UA = "montage-studio/1.0 (personal video tool)"
OK = {"cc0", "by", "by-sa", "pdm"}  # commercial-safe; NC/ND left out


def search_music(q, min_secs=30, n=20):
    url = (f"https://api.openverse.org/v1/audio/?q={urllib.parse.quote(q)}&category=music&license_type=commercial"
           f"&page_size={n}&length=medium,long")
    import time, urllib.error
    for k in range(4):  # Openverse rate-limits anonymous use: wait and retry politely
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40) as r:
                d = json.loads(r.read().decode()); break
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == 3:
                raise
            time.sleep(min(60, int(e.headers.get("Retry-After") or 0) or 8 * 2 ** k))
    out = []
    for x in d.get("results", []):
        secs = (x.get("duration") or 0) / 1000
        if x.get("license") in OK and secs >= min_secs and x.get("url"):
            out.append(dict(id=x["id"], title=x.get("title") or "untitled", author=x.get("creator") or "unknown",
                            license=f"CC {x['license'].upper()} {x.get('license_version') or ''}".strip().replace("CC CC0", "CC0").replace("CC PDM", "Public Domain Mark"),
                            page=x.get("foreign_landing_url"), url=x["url"], secs=secs, source=x.get("source")))
    out.sort(key=lambda c: abs(c["secs"] - max(min_secs, 90)))  # prefer tracks a bit longer than needed
    return out


def download(P, c):
    d = P.p("assets", "music"); d.mkdir(parents=True, exist_ok=True)
    ext = re.search(r"\.(mp3|ogg|wav|flac|m4a)(\?|$)", c["url"], re.I)
    f = d / f"{re.sub(r'[^A-Za-z0-9]+', '_', c['title'])[:40]}_{c['id'][:6]}.{ext.group(1).lower() if ext else 'mp3'}"
    req = urllib.request.Request(c["url"], headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        f.write_bytes(r.read())
    cf = P.p("credits.json")
    cr = json.loads(cf.read_text(encoding="utf-8")) if cf.exists() else {}
    cr[f.stem] = dict(file=f"music/{f.name}", title=c["title"], author=c["author"], license=c["license"], source=c["page"], url=c["url"], kind="music")
    cf.write_text(json.dumps(cr, indent=1, ensure_ascii=False), encoding="utf-8")
    return f
