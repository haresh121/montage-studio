"""Free stock photos and video: Pexels and Pixabay (free API keys in ~/.montage-studio/.env).

PEXELS_API_KEY=...   (https://www.pexels.com/api/)
PIXABAY_API_KEY=...  (https://pixabay.com/api/docs/)
Results join the same candidate list as the archives (studio research search ... --src pexels,pixabay,pexels_video).
"""
import json, os, urllib.parse, urllib.request
from .. import hw

UA = "montage-studio/1.0 (personal video tool)"


def key(name):
    v = os.environ.get(name)
    if v:
        return v
    for f in (hw.HOME / ".env", hw.Path.cwd() / ".env") if hasattr(hw, "Path") else (hw.HOME / ".env",):
        if f.exists():
            for line in f.read_text().splitlines():
                if line.startswith(name + "="):
                    return line.split("=", 1)[1].strip().strip('"')
    return None


def _get(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read().decode())


def search(src, q, n=8, orientation="portrait"):
    qq = urllib.parse.quote(q)
    if src.startswith("pexels"):
        k = key("PEXELS_API_KEY")
        if not k:
            print("  pexels: no PEXELS_API_KEY in ~/.montage-studio/.env - skipped"); return []
        if src == "pexels_video":
            d = _get(f"https://api.pexels.com/videos/search?query={qq}&per_page={n}&orientation={orientation}", {"Authorization": k})
            out = []
            for v in d.get("videos", []):
                files = sorted([f for f in v["video_files"] if f.get("width")], key=lambda f: -f["width"])
                best = next((f for f in files if f["width"] <= 1920), files[-1] if files else None)
                if best:
                    out.append(dict(src="pexels", kind="video", title=v.get("url", "").rstrip("/").split("/")[-1][:80], url=best["link"],
                                    thumb=v.get("image"), w=best["width"], h=best["height"], license="Pexels License",
                                    author=v.get("user", {}).get("name", ""), page=v.get("url"), date="", secs=v.get("duration")))
            return out
        d = _get(f"https://api.pexels.com/v1/search?query={qq}&per_page={n}&orientation={orientation}", {"Authorization": k})
        return [dict(src="pexels", kind="photo", title=p.get("alt") or "", url=p["src"]["large2x"], thumb=p["src"]["medium"],
                     w=p["width"], h=p["height"], license="Pexels License", author=p.get("photographer", ""), page=p.get("url"), date="")
                for p in d.get("photos", [])]
    k = key("PIXABAY_API_KEY")
    if not k:
        print("  pixabay: no PIXABAY_API_KEY in ~/.montage-studio/.env - skipped"); return []
    if src == "pixabay_video":
        d = _get(f"https://pixabay.com/api/videos/?key={k}&q={qq}&per_page={max(3, n)}&safesearch=true")
        out = []
        for v in d.get("hits", []):
            f = v["videos"].get("large") or v["videos"].get("medium")
            if f and f.get("url"):
                out.append(dict(src="pixabay", kind="video", title=v.get("tags", ""), url=f["url"], thumb=f.get("thumbnail") or v["videos"]["tiny"].get("thumbnail"),
                                w=f.get("width"), h=f.get("height"), license="Pixabay Content License", author=v.get("user", ""),
                                page=v.get("pageURL"), date="", secs=v.get("duration")))
        return out
    d = _get(f"https://pixabay.com/api/?key={k}&q={qq}&per_page={max(3, n)}&image_type=photo&safesearch=true")
    return [dict(src="pixabay", kind="photo", title=h.get("tags", ""), url=h.get("largeImageURL"), thumb=h.get("webformatURL"),
                 w=h.get("imageWidth"), h=h.get("imageHeight"), license="Pixabay Content License", author=h.get("user", ""),
                 page=h.get("pageURL"), date="") for h in d.get("hits", [])]
