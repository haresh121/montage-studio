#!/usr/bin/env python3
"""Word timing: voice.wav + lines.json -> words.json [{w, s, e, line}] (seconds).
Uses faster-whisper word timestamps, then maps them onto the script's own words (script spelling wins).
Words whisper missed get times interpolated inside their line; if whisper fails, words are spread by syllables.
  words.py AUDIO_DIR
"""
import json, re, sys, difflib
from pathlib import Path
import numpy as np

def syl(w):  # rough syllable count for proportional timing
    return max(1, len(re.findall(r"[aeiouy]+", w.lower())))

def norm(w): return re.sub(r"[^a-z0-9']", "", w.lower())

def main(d):
    d = Path(d); L = json.load(open(d / "lines.json")); heard = []
    try:
        from faster_whisper import WhisperModel
        m = WhisperModel("base.en", device="cpu", compute_type="int8")
        segs, _ = m.transcribe(str(d / "voice.wav"), language="en", word_timestamps=True, beam_size=5)
        heard = [(norm(w.word), w.start, w.end) for s in segs for w in s.words]
    except Exception as e:
        print("whisper failed, using syllable timing:", e)
    out = []
    for ln in L["lines"]:
        ws = ln["text"].split(); n = len(ws)
        hs = [h for h in heard if h[1] >= ln["start"] - 0.15 and h[2] <= ln["end"] + 0.15]
        sm = difflib.SequenceMatcher(None, [norm(w) for w in ws], [h[0] for h in hs])
        t = [None] * n
        for a, b, k in sm.get_matching_blocks():
            for j in range(k): t[a + j] = (hs[b + j][1], hs[b + j][2])
        # fill gaps by syllable share between known neighbours
        cum = np.cumsum([0] + [syl(w) for w in ws]); i = 0
        while i < n:
            if t[i] is None:
                j = i
                while j < n and t[j] is None: j += 1
                s0 = t[i - 1][1] if i > 0 else ln["start"]; s1 = t[j][0] if j < n else ln["end"]
                for k in range(i, j):
                    f0 = (cum[k] - cum[i]) / max(cum[j] - cum[i], 1); f1 = (cum[k + 1] - cum[i]) / max(cum[j] - cum[i], 1)
                    t[k] = (s0 + (s1 - s0) * f0, s0 + (s1 - s0) * f1)
                i = j
            else: i += 1
        for w, (s, e) in zip(ws, t): out.append({"w": w, "s": round(s, 3), "e": round(max(e, s + 0.05), 3), "line": ln["i"]})
    json.dump(out, open(d / "words.json", "w"), indent=0)
    got = sum(1 for _ in out); print(f"words.json: {got} words, {len(heard)} heard by whisper")

if __name__ == "__main__": main(sys.argv[1])
