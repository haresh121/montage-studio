"""project.json: the one timeline every pipeline writes and every renderer reads.

Minimal shape (see docs/PROJECT.md for every field):
{
  "title": "...", "pipeline": "explainer", "profile": "shorts", "language": "en", "style": "editorial-dark",
  "script": ["line one", "line two"],                       # what is spoken, one row per line
  "scenes": [{"id": "s1", "line": 0, "mood": "curious", "renderer": "html", "blocks": [...], "out": "slide"}],
  "captions": {"style": "punch"}, "music": {"source": "stable-audio"}
}
Timing comes from audio/lines.json + audio/words.json (written by `studio voice`); before the voice exists it is
estimated, so style frames work early.
"""
import json, re, unicodedata
from pathlib import Path

PROFILES = {  # name: (w, h, fps)
    "shorts": (1080, 1920, 30), "reels": (1080, 1920, 30), "tiktok": (1080, 1920, 30),
    "youtube": (1920, 1080, 30), "youtube4k": (3840, 2160, 30), "square": (1080, 1080, 30),
    "feed45": (1080, 1350, 30), "linkedin": (1920, 1080, 30), "cinema": (2560, 1080, 24),
}
SAFE = {  # fraction insets (top, right, bottom, left) that platform UI covers
    "shorts": (0.15, 0.12, 0.22, 0.06), "reels": (0.15, 0.12, 0.25, 0.06), "tiktok": (0.12, 0.14, 0.24, 0.06),
}
LANGS = {"en": "English", "hi": "Hindi", "te": "Telugu", "ta": "Tamil", "bn": "Bengali", "mr": "Marathi",
         "kn": "Kannada", "ml": "Malayalam", "gu": "Gujarati", "pa": "Punjabi", "or": "Odia", "as": "Assamese"}


def norm(w):
    """Loose word key that works for every script (drops punctuation and combining marks)."""
    w = unicodedata.normalize("NFC", w.lower())
    return "".join(ch for ch in w if ch.isalnum())


class Project:
    def __init__(self, path):
        self.dir = Path(path).resolve()
        self.file = self.dir / "project.json"
        self.d = json.loads(self.file.read_text(encoding="utf-8"))
        self.w, self.h, self.fps = PROFILES[self.d.get("profile", "shorts")]
        self.lang = self.d.get("language", "en")
        self.warn = []
        self._load_timing()
        self._time_scenes()

    # ---------- files
    def p(self, *parts):
        return self.dir.joinpath(*parts)

    def save(self):
        clean = json.loads(json.dumps(self.d, default=str))
        for s in clean.get("scenes", []):
            for k in [k for k in s if k.startswith("_")]:
                s.pop(k)
        self.file.write_text(json.dumps(clean, indent=1, ensure_ascii=False), encoding="utf-8")

    def update(self, key, **fields):
        """Merge fields into one top-level dict of project.json, re-reading the file first so edits made while a
        long command ran (music, voice) are kept. Only `key` changes on disk."""
        fresh = json.loads(self.file.read_text(encoding="utf-8"))
        merged = {**(fresh.get(key) or {}), **fields}
        fresh[key] = merged
        self.d[key] = {**(self.d.get(key) or {}), **fields}
        self.file.write_text(json.dumps(fresh, indent=1, ensure_ascii=False), encoding="utf-8")

    @property
    def script(self):
        return self.d.get("script", [])

    # ---------- timing
    def _load_timing(self):
        lf, wf = self.p("audio", "lines.json"), self.p("audio", "words.json")
        if wf.exists() and lf.exists():
            self.lines = json.loads(lf.read_text(encoding="utf-8"))
            self.words = json.loads(wf.read_text(encoding="utf-8"))
            self.estimated = False
        else:  # estimate: ~2.7 words/s for English, characters for other scripts
            self.lines, self.words, t = [], [], 0.3
            for i, line in enumerate(self.script):
                s0 = t
                for wd in line.split():
                    d = 0.1 + 0.045 * len(norm(wd)) if self.lang == "en" else 0.12 + 0.05 * len(norm(wd))
                    self.words.append(dict(w=wd, s=round(t, 3), e=round(t + d, 3), line=i)); t += d + 0.03
                self.lines.append(dict(i=i, text=line, s=round(s0, 3), e=round(t, 3))); t += 0.3
            self.estimated = True
        self.voice_end = self.lines[-1]["e"] if self.lines else 5.0
        self.end = self.d.get("duration") or round(self.voice_end + self.d.get("tail", 1.2), 3)

    def line_start(self, i):
        return self.lines[i]["s"]

    def find(self, word, t0=0.0, t1=1e9):
        """Time of a word inside [t0, t1). 'word#2' = second time it is heard."""
        nth = 1
        if "#" in word:
            word, n = word.rsplit("#", 1); nth = int(n)
        key, k = norm(word), 0
        for w in self.words:
            if t0 - 0.05 <= w["s"] < t1:
                wk = norm(w["w"])
                if wk == key or (len(key) > 3 and wk.startswith(key)):
                    k += 1
                    if k == nth:
                        return w["s"]
        return None

    def when(self, at, t0, t1, who):
        """'word' | '+1.2' (s after scene start) | number | None -> absolute seconds."""
        if at in (None, ""):
            return t0 + 0.05
        if isinstance(at, (int, float)):
            return t0 + float(at)
        if at.startswith("+"):
            return t0 + float(at[1:])
        t = self.find(at, t0, t1)
        if t is None:
            self.warn.append(f"{who}: word '{at}' not heard between {t0:.2f}s and {t1:.2f}s")
            return t0 + 0.2
        return max(t0, t - 0.08)  # visuals land a hair before the word

    def _time_scenes(self):
        sc = self.d.get("scenes", [])
        for k, s in enumerate(sc):
            s.setdefault("id", f"s{k + 1}")
            if k == 0:
                s["_t0"] = 0.0
                continue
            t = self.line_start(s["line"]) if "line" in s and s["line"] < len(self.lines) else sc[k - 1]["_t0"] + 3
            if s.get("at"):
                t2 = self.find(s["at"], t)
                if t2 is None:
                    self.warn.append(f"scene {s['id']}: start word '{s['at']}' not heard")
                else:
                    t = t2
            s["_t0"] = round(max(sc[k - 1]["_t0"] + 0.6, t - 0.12), 3)
        for k, s in enumerate(sc):
            s["_t1"] = sc[k + 1]["_t0"] if k + 1 < len(sc) else self.end
            s["_dur"] = round(s["_t1"] - s["_t0"], 3)

    def scene_words(self, s):
        return [w for w in self.words if s["_t0"] - 0.05 <= w["s"] < s["_t1"]]


def new(path, pipeline, profile="shorts", lang="en", title=""):
    d = Path(path)
    for sub in ("audio", "assets", "research", "clips", "renders"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    pj = d / "project.json"
    if not pj.exists():
        pj.write_text(json.dumps({"title": title or d.name, "pipeline": pipeline, "profile": profile, "language": lang,
                                  "style": "editorial-dark", "script": [], "scenes": [],
                                  "captions": {"style": "auto"}, "music": {"source": "stable-audio"}},
                                 indent=1, ensure_ascii=False), encoding="utf-8")
    return d
