"""Voice: Maya 2 Native everywhere (mlx-audio 4-bit on Mac, ONNX Runtime elsewhere), Kokoro as last resort.

studio voice PROJ [--engine auto|mlx|onnx|kokoro] [--voice Siddhant] [--profile NAME]
studio voice-profile add NAME CLIP [--lang en]   # 10 s clip -> clean 3-10 s reference + exact transcript
studio voice-profile list

Writes PROJ/audio/voice.wav (48 kHz mono), lines.json, words.json, lines/NNN.wav.
Each line is generated alone, checked (Whisper word match for English, length sanity for all), and redone with a new
seed when it fails, so one bad take never ruins the video.
"""
import json, math, os, re, sys, shutil, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf

from .. import hw
from ..project import Project, norm, LANGS

SR = 48000
VOICES_DIR = hw.HOME / "voices"
MODELS = hw.HOME / "models"
READ_LINE = {"en": "Every morning I walk past the old bakery on the corner. The smell of fresh bread drifts out of the "
                   "open window, and honestly? It's the best part of my day. Some things are simple, and that's exactly "
                   "why they matter.",
             "hi": "हर सुबह मैं कोने वाली पुरानी बेकरी के पास से गुज़रता हूँ। खुली खिड़की से ताज़ी ब्रेड की खुशबू आती है, और सच कहूँ तो, "
                   "यही मेरे दिन का सबसे अच्छा हिस्सा है। कुछ चीज़ें सीधी-सादी होती हैं, और इसीलिए वो मायने रखती हैं।"}
KOKORO = {"en": ("a", "am_michael"), "hi": ("h", "hm_omega")}  # Kokoro only covers these two of our languages
MAYA_DEFAULT = {"en": "Siddhant"}  # assumption: one male English default; any of the 20 voices works in any language


# ------------------------------------------------------------------ engines
class Engine:
    sr = 24000

    def say(self, text, lang, seed):  # -> float32 mono at self.sr
        raise NotImplementedError


class MayaMLX(Engine):
    """mlx-audio on Apple Silicon. Uses the 4-bit conversion made by `studio setup-models` when present."""
    def __init__(self, voice, profile, lang):
        from mlx_audio.tts.utils import load
        q4 = MODELS / "maya2-native-4bit"
        self.m = load(str(q4) if q4.exists() else "maya-research/maya2-native")
        self.voice, self.profile = voice, profile

    def say(self, text, lang, seed):
        kw = dict(lang_code=lang, temperature=0.9, seed=seed) if "seed" in self.m.generate.__code__.co_varnames else dict(lang_code=lang)
        if self.profile:
            kw.update(ref_audio=str(self.profile["wav"]), ref_text=self.profile["text"], ref_lang=self.profile["lang"])
        else:
            kw["voice"] = self.voice
        r = next(self.m.generate(text, **kw))
        self.sr = r.sample_rate
        return np.asarray(r.audio, dtype=np.float32).reshape(-1)


class MayaONNX(Engine):
    """ONNX Runtime build (moonbox-dev/maya2-native-ONNX): CUDA, DirectML or CPU."""
    def __init__(self, voice, profile, lang, device):
        d = MODELS / "maya2-onnx" / "fp16"
        if not d.exists():
            sys.exit("Maya 2 ONNX weights missing: run `studio setup-models --voice`")
        import onnxruntime as ort
        if device == "dml":  # pipeline.py only knows cpu/cuda: keep cpu IO binding, swap the provider list
            real = ort.InferenceSession
            ort.InferenceSession = lambda p, so=None, providers=None, **k: real(p, so, providers=["DmlExecutionProvider", "CPUExecutionProvider"], **k)
        sys.path.insert(0, str(d))
        import pipeline  # noqa: the model repo's own runtime
        self.t = pipeline.Maya(str(d), "cuda" if device == "cuda" else "cpu", threads=min(8, os.cpu_count() or 4))
        self.v = self.t.make_voice(str(profile["wav"]), profile["text"], profile["lang"]) if profile else voice

    def say(self, text, lang, seed):
        return np.asarray(self.t(text, lang=lang, voice=self.v, seed=seed, normalize=True), dtype=np.float32)


class Kokoro(Engine):
    def __init__(self, voice, lang):
        if lang not in KOKORO:
            sys.exit(f"Kokoro has no {LANGS.get(lang, lang)} voice; Maya 2 is needed for this language")
        from kokoro import KPipeline
        code, dv = KOKORO[lang]
        self.p, self.v = KPipeline(lang_code=code, repo_id="hexgrad/Kokoro-82M"), voice if voice and "_" in voice else dv

    def say(self, text, lang, seed):
        return np.concatenate([np.asarray(a, dtype=np.float32) for _, _, a in self.p(text, voice=self.v)])


def engine(kind, voice, profile, lang):
    h = hw.get()
    kind = h["tts"] if kind == "auto" else kind
    try:
        if kind == "mlx":
            return MayaMLX(voice, profile, lang), "maya2-mlx"
        if kind.startswith("onnx"):
            dev = {"onnx-cuda": "cuda", "onnx-dml": "dml"}.get(kind, "cpu")
            return MayaONNX(voice, profile, lang, dev), f"maya2-{kind}"
    except SystemExit:
        raise
    except Exception as e:  # fall back rather than stop the video
        print(f"  Maya 2 ({kind}) failed to load: {type(e).__name__}: {e} -> Kokoro", file=sys.stderr)
    return Kokoro(voice, lang), "kokoro"


# ------------------------------------------------------------------ checks
_whisper = None


def transcribe_words(wav_path, lang="en"):
    """[(word, start, end)] with Whisper (mlx on Mac, faster-whisper elsewhere)."""
    global _whisper
    if hw.get()["stt"] == "mlx":
        from mlx_audio.stt.generate import generate_transcription
        r = generate_transcription(model="mlx-community/whisper-large-v3-turbo-asr-fp16", audio=str(wav_path), word_timestamps=True)
        out = []
        for seg in getattr(r, "segments", []) or []:
            for w in seg.get("words", []):
                out.append((w["word"].strip(), w["start"], w["end"]))
        return out
    from faster_whisper import WhisperModel
    if _whisper is None:
        _whisper = WhisperModel("base" if lang != "en" else "base.en", device="cpu", compute_type="int8")
    segs, _ = _whisper.transcribe(str(wav_path), language=lang, word_timestamps=True, beam_size=1)
    return [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]


NUMW = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
           "eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion point and".split())


def match_ratio(text, heard):
    """Word match between script and what Whisper heard; numbers are ignored (Whisper writes '2023', the script says it)."""
    import difflib
    keep = lambda w: w and not w.isdigit() and w not in NUMW
    a = [norm(w) for w in text.split() if keep(norm(w))]
    b = [norm(w[0]) for w in heard if keep(norm(w[0]))]
    return difflib.SequenceMatcher(None, a, b).ratio() if a else 1.0


def trim(wav, sr, thresh=0.012):
    """Cut leading/trailing silence, keep 40 ms of air."""
    env = np.convolve(np.abs(wav), np.ones(int(sr * 0.01)) / (sr * 0.01), "same")
    idx = np.where(env > thresh * max(1e-6, env.max()))[0]
    if not len(idx):
        return wav
    a, b = max(0, idx[0] - int(sr * 0.04)), min(len(wav), idx[-1] + int(sr * 0.04))
    return wav[a:b]


def resample(wav, sr_in, sr_out=SR):
    if sr_in == sr_out:
        return wav
    from scipy.signal import resample_poly
    g = math.gcd(sr_in, sr_out)
    return resample_poly(wav, sr_out // g, sr_in // g).astype(np.float32)


def expected_secs(text, lang):
    n = len(text.split()) if lang == "en" else len(norm(text)) / 4.5  # assumption: ~4.5 letters per spoken "word" in Indic scripts
    return n / 2.7


# ------------------------------------------------------------------ main
def gap_after(line):
    return 0.42 if re.search(r"[.!?।]$", line.strip()) else 0.28


def run(proj, kind="auto", voice=None, profile_name=None, tries=3, only=None):
    P = Project(proj)
    lang = P.lang
    prof = load_profile(profile_name) if profile_name else None
    stored = P.d.get("voice", {})
    if not str(stored.get("engine", "")).startswith("maya"):  # a Kokoro voice name means nothing to Maya
        stored = {}
    voice = voice or stored.get("voice") or MAYA_DEFAULT.get(lang, "Siddhant")
    eng, used = engine(kind, voice, prof, lang)
    shown = prof["name"] if prof else (getattr(eng, "v", voice) if used == "kokoro" else voice)
    print(f"voice engine: {used}  language: {LANGS.get(lang, lang)}  voice: {shown}")
    out = P.p("audio", "lines"); out.mkdir(parents=True, exist_ok=True)
    takes = []
    for i, line in enumerate(P.script):
        f = out / f"{i:03d}.wav"
        if only is not None and i not in only and f.exists():
            takes.append(sf.read(f)[0].astype(np.float32)); continue
        best = None
        for k in range(tries):
            spoken = re.sub(r"\*", "", line)
            wav = trim(resample(eng.say(spoken, lang, seed=k * 7 + i), eng.sr), SR)
            dur, exp = len(wav) / SR, expected_secs(spoken, lang)
            ok_len = 0.45 * exp < dur < 2.4 * exp + 0.6
            score = 1.0
            if lang == "en" and ok_len:
                sf.write(f, wav, SR)
                score = match_ratio(spoken, transcribe_words(f, lang))
            good = ok_len and score >= 0.82
            if best is None or (good, score) > (best[0], best[1]):
                best = (good, score, wav)
            print(f"  line {i + 1}/{len(P.script)} take {k + 1}: {dur:.1f}s (expected ~{exp:.1f}s) match {score:.2f} {'ok' if good else 'retry'}")
            if good:
                break
        sf.write(f, best[2], SR)
        takes.append(best[2])
    # join with natural pauses
    lead, pieces, lines, t = 0.25, [np.zeros(int(0.25 * SR), np.float32)], [], 0.25
    for i, (line, wav) in enumerate(zip(P.script, takes)):
        lines.append(dict(i=i, text=line, s=round(t, 3), e=round(t + len(wav) / SR, 3), file=f"lines/{i:03d}.wav"))
        g = gap_after(line) if i + 1 < len(takes) else 0.4
        pieces += [wav, np.zeros(int(g * SR), np.float32)]
        t += len(wav) / SR + g
    full = np.concatenate(pieces)
    sf.write(P.p("audio", "voice.wav"), full, SR)
    P.p("audio", "lines.json").write_text(json.dumps(lines, indent=0, ensure_ascii=False), encoding="utf-8")
    words = word_times(P, lines, lang)
    P.p("audio", "words.json").write_text(json.dumps(words, indent=0, ensure_ascii=False), encoding="utf-8")
    P.d.setdefault("voice", {}).update(engine=used, voice=shown)
    P.save()
    print(f"voice.wav {len(full) / SR:.1f}s, {len(words)} words timed")


def word_times(P, lines, lang):
    """English: Whisper word times aligned to the script. Other scripts: spread by letters inside each line
    (lines are generated one by one, so line edges are exact and letter-share timing is close enough for captions)."""
    import difflib
    out = []
    for L in lines:
        ws = [w for w in L["text"].split() if norm(w)]
        times = [None] * len(ws)
        if lang == "en":
            try:
                heard = transcribe_words(P.p("audio", L["file"]), lang)
                sm = difflib.SequenceMatcher(None, [norm(w) for w in ws], [norm(h[0]) for h in heard])
                for a, b, n in sm.get_matching_blocks():
                    for j in range(n):
                        times[a + j] = (L["s"] + heard[b + j][1], L["s"] + heard[b + j][2])
            except Exception as e:
                print("  whisper word timing failed, using letter timing:", e)
        weights = [max(1, len(norm(w))) + 1 for w in ws]
        total, acc, dur = sum(weights), 0, L["e"] - L["s"]
        for j, w in enumerate(ws):
            if times[j] is None:
                s = L["s"] + dur * acc / total
                times[j] = (s, s + dur * weights[j] / total * 0.92)
            acc += weights[j]
        for j, w in enumerate(ws):
            out.append(dict(w=w, s=round(times[j][0], 3), e=round(times[j][1], 3), line=L["i"]))
    return out


# ------------------------------------------------------------------ voice profiles
def load_profile(name):
    d = VOICES_DIR / name
    if not (d / "meta.json").exists():
        sys.exit(f"no saved voice '{name}' (studio voice-profile list)")
    m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    m["wav"] = d / "ref.wav"
    return m


def list_profiles():
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
    out = []
    for d in sorted(VOICES_DIR.iterdir()):
        if (d / "meta.json").exists():
            m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
            out.append(m)
            print(f"{m['name']}: {m['secs']:.1f} s reference, {LANGS.get(m['lang'], m['lang'])}, saved {m['saved']}")
    if not out:
        print("no saved voices yet")
    return out


def add_profile(name, clip, lang="en"):
    """Clip of 10 s+ reading READ_LINE -> cleanest 3-10 s window ending on a pause, with its exact words."""
    import datetime
    tmp = hw.HOME / "tmp_clip.wav"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(clip), "-ac", "1", "-ar", "24000", str(tmp)], check=True)
    wav, sr = sf.read(tmp)
    if len(wav) / sr < 8:
        sys.exit(f"clip is {len(wav) / sr:.1f} s; please record at least 10 s")
    words = transcribe_words(tmp, lang)
    if not words:
        sys.exit("no speech found in the clip")
    best = None  # window [i..j] of words, 3-10 s, ending at a pause (gap > 0.25 s or sentence end)
    for i in range(len(words)):
        for j in range(i, len(words)):
            d = words[j][2] - words[i][1]
            if d > 10:
                break
            pause = j + 1 == len(words) or words[j + 1][1] - words[j][2] > 0.25 or re.search(r"[.!?।]$", words[j][0])
            if d >= 3 and pause and (best is None or d > best[2]):
                best = (i, j, d)
    if best is None:
        sys.exit("could not find a clean 3-10 s stretch; record again in a quiet room")
    i, j, d = best
    a, b = max(0, words[i][1] - 0.08), min(len(wav) / sr, words[j][2] + 0.12)
    d_ = VOICES_DIR / name; d_.mkdir(parents=True, exist_ok=True)
    sf.write(d_ / "ref.wav", wav[int(a * sr):int(b * sr)].astype(np.float32), sr)
    text = " ".join(w[0] for w in words[i:j + 1]).strip()
    meta = dict(name=name, lang=lang, text=text, secs=round(b - a, 2), saved=datetime.date.today().isoformat())
    (d_ / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.unlink(missing_ok=True)
    print(f"saved voice '{name}': {meta['secs']} s reference: \"{text}\"")
