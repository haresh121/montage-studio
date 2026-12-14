#!/usr/bin/env python3
"""Voice: check a reference clip, keep voice profiles, and speak a script line by line.

  voice.py line                                   print the line the user should read (>= 10 s)
  voice.py check REF.wav [--save NAME]            validate (>= 10 s, not clipped, not silent), clean, save profile
  voice.py profiles                               list saved profiles
  voice.py say script.txt OUT_DIR [--ref NAME|path] [--engine lux|kokoro] [--kokoro-voice am_michael]
               [--speed 1.0] [--gap 0.28] [--lead 0.25]
     -> OUT_DIR/voice.wav (48 kHz mono) + OUT_DIR/lines.json [{i,text,start,end}]

Assumptions: script.txt = one line per row; lines starting with '#' are skipped.
Dialogue: start a row with a SPEAKER name and a colon ("MIA: Did you hear that?"). Rows without a name (or "NARRATOR:")
use the narrator voice (--ref clone, or Kokoro). Characters get Kokoro voices from --cast cast.json
{"MIA": {"voice": "af_bella"}, "BO": {"voice": "am_puck", "speed": 1.05}}; unknown speakers get distinct voices automatically.
LuxTTS needs a reference clip; Kokoro is the fallback (stock voices, no cloning).
"""
import argparse, json, os, re, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np, soundfile as sf

HOME = Path(os.environ.get("SHORTVOICE_HOME", Path.home() / ".shortvoice"))
PROF = HOME / "profiles"
SR = 48000
READ_LINE = ("Every morning I walk past the old bakery on the corner. The smell of fresh bread drifts "
             "out of the open window, and honestly? It's the best part of my day. Some things are simple, "
             "and that's exactly why they matter.")

def ffload(path, sr=SR):
    """Decode any audio file to mono float32 at sr via ffmpeg (handles mp3/m4a/ogg/wav)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

def trim(x, sr, thr_db=-42, pad=0.06):
    """Cut leading/trailing silence (20 ms frames under thr_db), keep a small pad."""
    f = int(sr * 0.02); n = len(x) // f
    if n == 0: return x
    rms = np.sqrt((x[:n * f].reshape(n, f) ** 2).mean(1) + 1e-12); db = 20 * np.log10(rms)
    on = np.where(db > thr_db)[0]
    if len(on) == 0: return x[:0]
    a = max(0, on[0] * f - int(pad * sr)); b = min(len(x), (on[-1] + 1) * f + int(pad * sr))
    return x[a:b]

def pauses(x, sr, thr_db=-38, min_s=0.12):
    """Midpoints (s) of quiet gaps >= min_s inside the clip."""
    f = int(sr * 0.02); n = len(x) // f
    q = 20 * np.log10(np.sqrt((x[:n * f].reshape(n, f) ** 2).mean(1) + 1e-12)) < thr_db
    out, i = [], 0
    while i < n:
        if q[i]:
            j = i
            while j < n and q[j]: j += 1
            if (j - i) * 0.02 >= min_s and i > 0 and j < n: out.append((i + j) / 2 * 0.02)
            i = j
        else: i += 1
    return out

def prompt_window(y, sr, lo=3.0, hi=6.0):
    """LuxTTS paces badly with prompts over ~6 s (tested): keep the longest pause-ended prefix in [lo, hi]."""
    cand = [p for p in pauses(y, sr) if lo <= p <= hi]
    cut = max(cand) if cand else min(hi, len(y) / sr)
    return y[:int(cut * sr)]

def cmd_line(_):
    print("Please record yourself reading this aloud (quiet room, phone mic is fine, 10+ seconds):\n")
    print(f'"{READ_LINE}"')

def cmd_check(a):
    x = ffload(a.ref)
    dur = len(x) / SR; peak = float(np.abs(x).max() + 1e-9)
    clip = float((np.abs(x) > 0.99).mean())
    y = trim(x, SR); spoken = len(y) / SR
    rep = {"seconds": round(dur, 2), "spoken_seconds": round(spoken, 2), "peak": round(peak, 3), "clipped_ratio": round(clip, 5)}
    probs = []
    if spoken < 10: probs.append(f"only {spoken:.1f} s of speech; need at least 10 s")
    if peak < 0.05: probs.append("very quiet; move closer to the mic")
    if clip > 0.001: probs.append("clipping (distorted); record a little quieter")
    rep["ok"] = not probs; rep["problems"] = probs
    if not probs and a.save:
        y = y / max(np.abs(y).max(), 1e-6) * 0.7  # peak-normalise the cleaned clip
        PROF.mkdir(parents=True, exist_ok=True)
        sf.write(PROF / f"{a.save}.wav", y, SR)
        pw = prompt_window(y, SR); sf.write(PROF / f"{a.save}.prompt.wav", pw, SR); rep["prompt_seconds"] = round(len(pw) / SR, 2)
        json.dump({"name": a.save, "source": str(a.ref), "seconds": round(spoken, 2), "saved": time.strftime("%Y-%m-%d %H:%M")},
                  open(PROF / f"{a.save}.json", "w"), indent=1)
        rep["profile"] = str(PROF / f"{a.save}.wav")
    print(json.dumps(rep, indent=1)); sys.exit(0 if not probs else 2)

def cmd_profiles(_):
    PROF.mkdir(parents=True, exist_ok=True)
    ps = sorted(PROF.glob("*.json"))
    if not ps: print("no saved voice profiles"); return
    for p in ps: m = json.load(open(p)); print(f"{m['name']}: {m['seconds']} s, saved {m['saved']}")

def ref_path(ref):
    if ref is None: return None
    p = Path(ref)
    if p.exists(): return p
    q = PROF / f"{ref}.wav"
    if q.exists(): return q
    sys.exit(f"voice profile or file not found: {ref}")

class Lux:
    def __init__(self, ref):
        from zipvoice.luxvoice import LuxTTS
        import torch
        dev = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
        self.m = LuxTTS("YatharthS/LuxTTS", device=dev, threads=max(1, os.cpu_count() or 2))
        ref = Path(ref); pr = ref.with_suffix(".prompt.wav") if not ref.name.endswith(".prompt.wav") else ref
        if not pr.exists():  # a raw clip path: cut a clean window next to the work files
            y = trim(ffload(ref), SR); pr = Path("ref.prompt.wav"); sf.write(pr, prompt_window(y, SR), SR)
        plen = sf.info(str(pr)).duration
        self.p = self.m.encode_prompt(str(pr), duration=plen + 0.5, rms=0.01)
        import librosa
        heard = self.m.transcriber(librosa.load(str(pr), sr=16000)[0])["text"]
        self.wps = max(1.5, len(heard.split()) / plen)  # reference speaking rate, used to correct pacing
        print(f"reference window {plen:.1f} s, {self.wps:.2f} words/s: {heard.strip()}")
    def say(self, text, speed):
        w = self.m.generate_speech(text, self.p, num_steps=4, t_shift=0.9, speed=speed, return_smooth=False)
        return w.numpy().squeeze().astype(np.float32), 48000

class Checker:
    """faster-whisper check that each generated line says the right words."""
    def __init__(self):
        from faster_whisper import WhisperModel
        self.m = WhisperModel("base.en", device="cpu", compute_type="int8")
    def score(self, w):
        import difflib
        x = resample(w, SR)[::3]  # 48k -> 16k (good enough for a check)
        segs, _ = self.m.transcribe(x.astype(np.float32), language="en", beam_size=1)
        return " ".join(s.text for s in segs)
    @staticmethod
    def sim(a, b):
        import difflib
        n = lambda s: re.sub(r"[^a-z0-9 ]", "", s.lower()).split()
        return difflib.SequenceMatcher(None, n(a), n(b)).ratio()

class Kokoro:
    _pipes = {}
    def __init__(self, voice):
        from kokoro import KPipeline
        lang = "b" if voice.startswith("b") else "a"
        if lang not in Kokoro._pipes: Kokoro._pipes[lang] = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
        self.pipe = Kokoro._pipes[lang]; self.v = voice
    def say(self, text, speed):
        parts = [r.audio.cpu().numpy() for r in self.pipe(text, voice=self.v, speed=speed)]
        return np.concatenate(parts).astype(np.float32), 24000

POOL = ["af_bella", "am_puck", "bf_emma", "am_fenrir", "af_nicole", "bm_lewis", "af_sky", "am_eric"]
SPK = re.compile(r"^([A-Z][A-Z0-9 _'-]{0,23}):\s*")
def split_speaker(line):
    m = SPK.match(line)
    if not m: return None, line
    who = m.group(1).strip(); text = line[m.end():].strip().strip('"').strip("“”")
    return (None if who == "NARRATOR" else who), text

def resample(x, sr):
    if sr == SR: return x
    import torch, torchaudio
    return torchaudio.functional.resample(torch.from_numpy(x), sr, SR).numpy()

def clean_text(s):
    # spell out symbols TTS models stumble on; keep it minimal
    s = s.replace("*", "")  # *word* marks a caption keyword; not spoken differently
    s = s.replace("%", " percent").replace("&", " and ").replace("—", ", ").replace("–", ", ")
    return re.sub(r"\s+", " ", s).strip()

def cmd_say(a):
    rows = [l.strip() for l in open(a.script, encoding="utf-8") if l.strip() and not l.strip().startswith("#")]
    lines = [split_speaker(r) for r in rows]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    ref = ref_path(a.ref)
    eng = a.engine or ("lux" if ref else "kokoro")
    if eng == "lux" and ref is None: sys.exit("LuxTTS needs --ref (a saved profile name or a clip path)")
    cast = json.load(open(a.cast)) if a.cast and Path(a.cast).exists() else {}
    used = {c.get("voice") for c in cast.values()}; pool = [v for v in POOL if v not in used and v != a.kokoro_voice]
    for who, _ in lines:
        if who and who not in cast: cast[who] = {"voice": pool.pop(0) if pool else "af_bella"}
    if a.cast: json.dump(cast, open(a.cast, "w"), indent=1)  # remember auto-picked voices for the series
    t0 = time.time()
    narr = Lux(ref) if eng == "lux" else Kokoro(a.kokoro_voice)
    voices = {None: narr}
    for who, c in cast.items(): voices[who] = Kokoro(c["voice"])
    if eng == "lux" and a.speed == 1.0: a.speed = 0.8
    chk = None if a.no_check else Checker()
    gap = np.zeros(int(a.gap * SR), np.float32); audio = [np.zeros(int(a.lead * SR), np.float32)]; t = a.lead; meta = []
    for i, (who, line) in enumerate(lines):
        tts = voices[who]; best = None
        speed = a.speed if who is None else cast[who].get("speed", 1.0)
        target = getattr(tts, "wps", None)
        hi = a.max_wps or (target * 1.25 if target else None); lo = hi * 0.85 if hi else None
        for attempt in range(4):
            w, sr = tts.say(clean_text(line), speed)
            w = trim(resample(w, sr), SR, pad=0.03); dur = len(w) / SR
            wps = len(line.split()) / max(dur, 0.1); sim = 1.0
            if chk: sim = Checker.sim(line, chk.score(w))
            off = 0 if not hi or lo <= wps <= hi else min(abs(wps - lo), abs(wps - hi)) / hi
            if who is not None and wps <= (hi or 99): off = 0  # characters may speak slower, never faster than the cap
            score = sim - off
            if best is None or score > best[0]: best = (score, w)
            if sim >= 0.85 and off == 0: break
            if off: speed *= max(0.6, min(1.6, ((lo + hi) / 2) / wps))
            print(f"  retry line {i+1}: words match {sim:.2f}, {wps:.1f} words/s")
        w = best[1]
        meta.append({"i": i, "speaker": who, "text": line, "start": round(t, 3), "end": round(t + len(w) / SR, 3)})
        audio += [w, gap]; t += len(w) / SR + a.gap
        print(f"line {i+1}/{len(lines)} [{who or 'narrator'}]: {len(w)/SR:.2f} s, match {best[0]:.2f}")
    y = np.concatenate(audio + [np.zeros(int(0.6 * SR), np.float32)])
    y = y / max(np.abs(y).max(), 1e-6) * 0.89
    sf.write(out / "voice.wav", y, SR)
    json.dump({"engine": eng, "ref": str(ref) if ref else a.kokoro_voice, "cast": cast, "duration": round(len(y) / SR, 3), "lines": meta},
              open(out / "lines.json", "w"), indent=1)
    print(f"voice.wav {len(y)/SR:.1f} s in {time.time()-t0:.0f} s; cast: {cast}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("line").set_defaults(f=cmd_line)
    c = sp.add_parser("check"); c.add_argument("ref"); c.add_argument("--save"); c.set_defaults(f=cmd_check)
    sp.add_parser("profiles").set_defaults(f=cmd_profiles)
    s = sp.add_parser("say"); s.add_argument("script"); s.add_argument("out"); s.add_argument("--ref")
    s.add_argument("--engine", choices=["lux", "kokoro"]); s.add_argument("--kokoro-voice", default="am_michael")
    s.add_argument("--speed", type=float, default=1.0); s.add_argument("--gap", type=float, default=0.28)
    s.add_argument("--lead", type=float, default=0.25); s.add_argument("--no-check", action="store_true")
    s.add_argument("--cast", help="cast.json: character -> Kokoro voice (created/updated automatically)")
    s.add_argument("--max-wps", type=float, help="cap speaking rate, words/s (calm story ~2.6, punchy fact ~3.3)"); s.set_defaults(f=cmd_say)
    a = ap.parse_args(); a.f(a)
