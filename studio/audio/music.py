"""Scene-aware score: the music changes only where the story turns, on the beat.

studio music-plan PROJ            scenes' "mood" -> audio/music_plan.json (edit it, approve it with the scene plan)
studio music PROJ [--source stable-audio|minimax|library|none]   -> audio/music.wav + audio/music_cues.json

Sources
  stable-audio  Stable Audio 3 small-music. Mac: mlx-audio (4-bit). Elsewhere: 4-bit ONNX (onnxruntime). Default.
  minimax       MiniMax Music 3 (mlx 4-bit, big machines only). Songs/vocals; needs "AI-generated" disclosure.
  library       free Creative Commons music from Openverse (Jamendo, ccMixter, Freesound...), credited automatically.
Every section shares one key, tempo and instrument palette, so changes sound like one score, not a playlist.
"""
import json, math, re, sys
from pathlib import Path
import numpy as np
import soundfile as sf

from .. import hw
from ..project import Project

SR = 48000
MOODS = {  # mood: (prompt words, library query, intensity 0-1)
    "calm": ("gentle, soft, sparse, ambient pads", "calm ambient", 0.3),
    "curious": ("light pizzicato strings, playful plucks, curious", "curious pizzicato", 0.45),
    "mysterious": ("mysterious, airy pads, music box, subtle", "mysterious", 0.4),
    "tense": ("tense, low pulse, ticking percussion, suspense", "suspense tension", 0.65),
    "dark": ("dark, ominous low drones, slow", "dark ominous", 0.55),
    "dramatic": ("dramatic, big drums, driving strings", "dramatic cinematic", 0.85),
    "sad": ("melancholic piano, slow strings, emotional", "sad piano", 0.35),
    "hopeful": ("hopeful, warm, rising strings and piano", "hopeful inspiring", 0.55),
    "triumphant": ("uplifting, triumphant, brass, full drums", "epic triumphant", 0.9),
    "playful": ("playful, bouncy, ukulele, light percussion", "playful happy", 0.55),
    "upbeat": ("upbeat, energetic, modern beat, synth bass", "upbeat energetic", 0.75),
    "epic": ("epic orchestral, huge drums, choir pads", "epic orchestral", 1.0),
    "shock": ("sparse, tense, minimal, low hits", "tension hit", 0.5),
}
INTO = ("start", "crossfade", "riser", "hit", "drop", "layer")


# ------------------------------------------------------------------ plan
def make_plan(proj, base=None, key=None, bpm=None):
    P = Project(proj)
    m = P.d.get("music", {})
    sc = P.d["scenes"]
    sections = []
    for s in sc:
        mood = s.get("mood", sections[-1]["mood"] if sections else "curious")
        force = s.get("music")  # optional per scene: "keep" | "change" | one of INTO
        if sections and mood == sections[-1]["mood"] and force in (None, "keep"):
            sections[-1]["t1"] = s["_t1"]; sections[-1]["scenes"].append(s["id"])
            continue
        prev = sections[-1]["mood"] if sections else None
        into = "start" if not sections else (force if force in INTO else default_into(prev, mood))
        sections.append(dict(id=f"m{len(sections) + 1}", t0=s["_t0"], t1=s["_t1"], mood=mood, into=into, scenes=[s["id"]],
                             intensity=MOODS.get(mood, MOODS["curious"])[2]))
    plan = dict(source=m.get("source", "stable-audio"), base=base or m.get("base", "cinematic documentary score, piano and strings"),
                key=key or m.get("key", "D minor"), bpm=int(bpm or m.get("bpm", 90)), sections=sections,
                note="One section per story turn. 'into' = how this section arrives: crossfade | riser | hit | drop | layer.")
    for x in sections:
        x["prompt"] = section_prompt(plan, x)
    out = P.p("audio", "music_plan.json")
    out.write_text(json.dumps(plan, indent=1), encoding="utf-8")
    for x in sections:
        print(f"{x['id']} {x['t0']:6.2f}-{x['t1']:6.2f}s  {x['mood']:11} into={x['into']:9} scenes {','.join(x['scenes'])}")
    return plan


def default_into(prev, mood):
    up = MOODS.get(mood, (0, 0, .5))[2] - MOODS.get(prev, (0, 0, .5))[2]
    if mood == "shock":
        return "hit"
    if up > 0.25:
        return "riser"
    if up < -0.35:
        return "drop"
    return "crossfade"


def section_prompt(plan, x):
    words = MOODS.get(x["mood"], (x["mood"], "", 0.5))[0]
    return f"{plan['base']}, {words}, {plan['key']}, {plan['bpm']} BPM, instrumental, no vocals"


# ------------------------------------------------------------------ generators
class SA3Onnx:
    """Stable Audio 3 small-music, 4-bit ONNX (lsb/stable-audio-3-small-music-onnx). ~1x real time on 2 CPU cores."""
    def __init__(self):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.d = hw.HOME / "models" / "sa3-small-music-onnx"
        if not self.d.exists():
            sys.exit("Stable Audio 3 ONNX missing: run `studio setup-models --music`")
        so = ort.SessionOptions()
        prov = [p for p in ("CUDAExecutionProvider", "DmlExecutionProvider") if p in ort.get_available_providers()] + ["CPUExecutionProvider"]
        S = lambda f: ort.InferenceSession(str(self.d / "onnx" / f), so, providers=prov)
        self.tok = Tokenizer.from_file(str(self.d / "tokenizer" / "tokenizer.json"))
        self.text, self.num, self.dit, self.dec = S("text_encoder_q4.onnx"), S("number_conditioner.onnx"), S("dit_q4.onnx"), S("decoder_q4.onnx")

    def gen(self, prompt, secs, seed=0, steps=8):
        ids = self.tok.encode(prompt).ids[:256]
        inp = np.zeros((1, 256), np.int64); inp[0, :len(ids)] = ids
        mask = (inp != 0).astype(np.int64); mask[0, :len(ids)] = 1
        hid = self.text.run(None, {"input_ids": inp, "attention_mask": mask})[0]
        emb = self.num.run(None, {"seconds": np.array([math.ceil(secs)], np.float32)})[0]  # trained on whole seconds
        cross, glob = np.concatenate([hid, emb], 1).astype(np.float32), emb[:, 0].astype(np.float32)
        T = math.ceil(secs * 44100 / 8192) * 2
        t = np.linspace(1, 0, steps + 1, dtype=np.float32)
        sig = 1 / (1 + np.exp(2.0 - t * 8.2))  # logSNR schedule from -6.2 to 2.0 (same as the reference sampler)
        sig[t <= 0], sig[t >= 1] = 0, 1
        rng = np.random.default_rng(seed)
        x = rng.standard_normal((1, 256, T)).astype(np.float32)
        feeds = dict(cross_attn_cond=cross, global_embed=glob, local_add_cond=np.zeros((1, 257, T), np.float32),
                     padding_mask=np.ones((1, T), bool))
        for i in range(steps):  # ping-pong sampler
            den = x - sig[i] * self.dit.run(None, dict(feeds, x=x, t=np.array([sig[i]], np.float32)))[0]
            x = den if i == steps - 1 else ((1 - sig[i + 1]) * den + sig[i + 1] * rng.standard_normal(x.shape)).astype(np.float32)
        a = np.clip(self.dec.run(None, {"latents": x})[0][0][:, :int(secs * 44100)], -1, 1)
        return a.T, 44100


class SA3Mlx:
    def __init__(self):
        from mlx_audio.music import load
        q4 = hw.HOME / "models" / "stable-audio-3-small-music-4bit"
        self.m = load(str(q4) if q4.exists() else "mlx-community/stable-audio-3-small-music")

    def gen(self, prompt, secs, seed=0, steps=8):
        r = next(self.m.generate(prompt, duration=float(secs), steps=steps, seed=seed))
        a = np.asarray(r.audio, np.float32)
        return (a if a.ndim == 2 else a[:, None]), r.sample_rate


class MiniMaxMlx:
    def __init__(self):
        from mlx_audio.music import load
        self.m = load("mlx-community/MiniMax-Music3-4bit")

    def gen(self, prompt, secs, seed=0, steps=30, lyrics="[instrumental]"):
        r = next(self.m.generate(text=prompt, lyrics=lyrics, duration=float(secs), steps=steps, seed=seed))
        a = np.asarray(r.audio, np.float32)
        return (a if a.ndim == 2 else a[:, None]), r.sample_rate


def generator(source):
    h = hw.get()
    if source == "minimax":
        if not (h["apple_silicon"] and h["mlx_audio"] and h["minimax_ok"]):
            print("MiniMax Music 3 needs an Apple Silicon Mac with 32 GB+ (4-bit MLX); using Stable Audio 3")
        else:
            return MiniMaxMlx(), "minimax-music3-mlx-4bit"
    if h["apple_silicon"] and h["mlx_audio"]:
        try:
            return SA3Mlx(), "stable-audio-3-mlx"
        except Exception as e:
            print("mlx Stable Audio failed, trying ONNX:", e)
    return SA3Onnx(), "stable-audio-3-onnx-q4"


# ------------------------------------------------------------------ library (Openverse)
def library_track(P, sec, used):
    from ..research.musiclib import search_music, download
    q = MOODS.get(sec["mood"], (0, sec["mood"], 0))[1]
    cands = []
    for query in (q, sec["mood"], "instrumental background"):  # broaden until something fits
        cands = [c for c in search_music(query, min_secs=max(30, sec["t1"] - sec["t0"])) if c["id"] not in used]
        if cands:
            break
    for c in cands:
        if c["id"] in used:
            continue
        try:
            path = download(P, c)
            used.add(c["id"])
            return path
        except Exception as e:
            print("  skip track:", e)
    raise RuntimeError(f"no library track found for mood '{sec['mood']}'")


# ------------------------------------------------------------------ assembly helpers
def to48(a, sr):
    from scipy.signal import resample_poly
    if a.ndim == 1:
        a = a[:, None]
    if a.shape[1] == 1:
        a = np.repeat(a, 2, 1)
    if sr != SR:
        g = math.gcd(sr, SR)
        a = resample_poly(a, SR // g, sr // g, axis=0)
    return a.astype(np.float32)


def first_downbeat(a, bpm):
    """Offset (s) of the first strong beat, so a section can start on the beat."""
    try:
        import librosa
        y = a.mean(1)
        _, beats = librosa.beat.beat_track(y=y, sr=SR, start_bpm=bpm, units="time")
        return float(beats[0]) if len(beats) and beats[0] < 60 / bpm * 2 else 0.0
    except Exception:
        return 0.0


def fit_tempo(a, bpm):
    """Library tracks: stretch toward the plan's tempo when within 12%."""
    try:
        import librosa
        tempo = float(np.atleast_1d(librosa.beat.beat_track(y=a.mean(1), sr=SR)[0])[0])
        r = bpm / tempo
        for k in (0.5, 2.0):  # half/double time counts as a match
            if abs(r * k - 1) < abs(r - 1):
                r *= k
        if 0.88 < r < 1.12 and abs(r - 1) > 0.02:
            return np.stack([librosa.effects.time_stretch(a[:, c], rate=r) for c in range(2)], 1).astype(np.float32)
    except Exception:
        pass
    return a


def riser(n):
    t = np.linspace(0, 1, n, dtype=np.float32)
    rng = np.random.default_rng(3)
    noise = rng.standard_normal(n).astype(np.float32)
    from scipy.signal import butter, sosfilt
    out = np.zeros(n, np.float32)
    for k in range(8):  # rising band-passed noise in 8 steps
        lo = 300 * 2 ** (k * 0.6); sl = slice(k * n // 8, (k + 1) * n // 8)
        sos = butter(2, [lo, min(lo * 2.5, 20000)], "bandpass", fs=SR, output="sos")
        out[sl] = sosfilt(sos, noise)[sl]
    sweep = np.sin(2 * np.pi * np.cumsum(200 + 1800 * t ** 2) / SR) * 0.15
    return np.repeat(((out * 0.5 + sweep) * t ** 2.2)[:, None], 2, 1) * 0.35


def boom(n=int(0.9 * SR)):
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * (55 * t + 40 * (1 - np.exp(-t * 18)) / 18)) * np.exp(-t * 4.5)
    return np.repeat((s * 0.6)[:, None], 2, 1).astype(np.float32)


def lowpass(a, cutoff):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, cutoff, "lowpass", fs=SR, output="sos"), a, axis=0).astype(np.float32)


# ------------------------------------------------------------------ main
def run(proj, source=None, seed=0):
    P = Project(proj)
    pf = P.p("audio", "music_plan.json")
    plan = json.loads(pf.read_text(encoding="utf-8")) if pf.exists() else make_plan(proj)
    source = source or plan.get("source", "stable-audio")
    if source == "none":
        print("no music (source none)"); return
    total = P.end
    secs = plan["sections"]
    secs[-1]["t1"] = max(secs[-1]["t1"], total)
    bar = 4 * 60 / plan["bpm"]
    gen, used = (None, "library") if source == "library" else generator(source)
    print(f"music source: {used}  key {plan['key']}  {plan['bpm']} BPM  {len(secs)} sections")
    credits, picked = [], set()
    # merge 'layer' sections into their parent so they share one take
    takes = []
    for x in secs:
        if x["into"] == "layer" and takes:
            takes[-1]["parts"].append(x); continue
        takes.append(dict(parts=[x]))
    out = np.zeros((int((total + 2) * SR), 2), np.float32)
    cues = []
    for k, tk in enumerate(takes):
        x0, x1 = tk["parts"][0], tk["parts"][-1]
        dur = x1["t1"] - x0["t0"] + bar * 1.5
        if gen is None:
            try:
                path = library_track(P, x0, picked)
            except Exception as e:
                print(f"  library music unavailable ({e}); generating this section with Stable Audio 3 instead")
                gen, used = generator("stable-audio")
        if gen is None:
            a, sr = sf.read(path, always_2d=True)
            a = fit_tempo(to48(a, sr), plan["bpm"])
            credits.append(path.name)
        else:
            a, sr = gen.gen(x0["prompt"], min(120, dur), seed=seed + k)
            a = to48(a, sr)
        while len(a) < dur * SR:  # loop on bar lines if short
            n = int(bar * 2 * SR)
            a = np.concatenate([a[:-n], a[-n:] * np.linspace(1, 0, n)[:, None] + a[:n] * np.linspace(0, 1, n)[:, None], a[n:]])
        a = a[int(first_downbeat(a, plan["bpm"]) * SR):]
        # intensity: gain + filter (calm sections darker), per layered part
        for j, part in enumerate(tk["parts"]):
            s0 = int((part["t0"] - x0["t0"]) * SR); s1 = int((part["t1"] - x0["t0"]) * SR) if j + 1 < len(tk["parts"]) else len(a)
            seg = a[s0:s1]
            if part["intensity"] < 0.5:
                seg = lowpass(seg, 1200 + 6000 * part["intensity"])
            fade = min(len(seg), int(bar * SR))  # ease into the new layer over a bar
            w = np.linspace(0, 1, fade)[:, None]
            seg[:fade] = a[s0:s0 + fade] * (1 - w) + seg[:fade] * w if j else seg[:fade]
            a[s0:s1] = seg * (0.55 + 0.45 * part["intensity"])
        start = int(x0["t0"] * SR)
        into = x0["into"]
        if into in ("start", "crossfade", "layer"):
            xf = int(bar * SR) if into == "crossfade" else int(0.05 * SR)
            a0 = max(0, start - xf // 2)
            w = np.linspace(0, 1, xf)[:, None]
            out[a0:a0 + xf] *= np.sqrt(1 - w)  # equal-power fade out of the previous take
            out[a0 + xf:] = 0
            seg = a[:len(out) - a0]
            seg[:xf] *= np.sqrt(w[:len(seg)])
            out[a0:a0 + len(seg)] += seg
        elif into in ("riser", "hit"):
            if into == "riser":
                n = int(bar * SR); r0 = max(0, start - n)
                out[r0:start] *= np.linspace(1, 0.25, start - r0)[:, None]
                out[r0:start] += riser(start - r0)
            out[start:] = 0
            out[max(0, start - int(0.06 * SR)):start] *= np.linspace(1, 0, min(start, int(0.06 * SR)))[:, None]
            b = boom(); out[start:start + len(b)] += b[:len(out) - start]
            seg = a[:len(out) - start]; out[start:start + len(seg)] += seg
        elif into == "drop":
            f = int(0.15 * SR); gap = int(x0.get("gap", 0.7) * SR)
            out[max(0, start - f):start] *= np.linspace(1, 0, min(start, f))[:, None]
            out[start:] = 0
            s1 = start + gap; seg = a[:len(out) - s1].copy()
            n = min(len(seg), int(0.4 * SR)); seg[:n] *= np.linspace(0, 1, n)[:, None]
            out[s1:s1 + len(seg)] += seg
        cues.append(dict(section=x0["id"], t=round(x0["t0"], 3), into=into, mood=x0["mood"]))
    # end: fade the last bar
    e = int(total * SR); f = int(min(2.5, bar) * SR)
    out[e - f:e] *= np.linspace(1, 0, f)[:, None]; out = out[:e]
    peak = np.abs(out).max() or 1
    out *= 0.89 / peak
    sf.write(P.p("audio", "music.wav"), out, SR)
    P.p("audio", "music_cues.json").write_text(json.dumps(dict(source=used, cues=cues, library=credits), indent=1), encoding="utf-8")
    P.d.setdefault("music", {})["used"] = used
    P.save()
    print(f"music.wav {total:.1f}s, {len(cues)} sections: " + ", ".join(f"{c['t']:.1f}s {c['into']}" for c in cues))
