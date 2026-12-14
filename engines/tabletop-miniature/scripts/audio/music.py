#!/usr/bin/env python3
"""Music bed with MusicGen small, one fresh track per video.

  music.py "prompt" SECONDS OUT.wav [--engine auto|mlx|torch|code] [--seed N]

auto: on an Apple Silicon Mac uses MLX (pip package mlx-audiocraft, MusicGen small on the Apple GPU);
elsewhere uses Hugging Face transformers on CPU/GPU; if both fail, writes a code-made ambient bed so a render never stops.
MusicGen small makes up to ~30 s well; longer beds continue the first chunk using its last seconds as an audio prompt.
Prompts: no artist names; describe genre, mood, instruments, tempo, "no vocals".
"""
import argparse, platform, sys, time
import numpy as np, soundfile as sf

CHUNK = 28.0

def fade(x, sr, a=0.4, b=1.5):
    n = len(x); x = x.copy()
    x[:int(a * sr)] *= np.linspace(0, 1, int(a * sr)); x[n - int(b * sr):] *= np.linspace(1, 0, int(b * sr))
    return x

def xfade(a, b, sr, s=2.0):
    k = int(s * sr); r = np.linspace(0, 1, k)
    return np.concatenate([a[:-k], a[-k:] * (1 - r) + b[:k] * r, b[k:]])

def mlx_gen(prompt, dur, seed):
    from mlx_audiocraft import MusicGen
    m = MusicGen.get_pretrained("facebook/musicgen-small"); out = None; sr = m.sample_rate
    while out is None or len(out) / sr < dur:
        m.set_generation_params(duration=min(CHUNK, dur - (0 if out is None else len(out) / sr) + 2.5))
        w = np.array(m.generate([prompt])[0]).T
        w = w[:, 0] if w.ndim == 2 else w
        out = w if out is None else xfade(out, w, sr)
    return out.astype(np.float32), sr

def torch_gen(prompt, dur, seed):
    import torch
    from transformers import AutoProcessor, MusicgenForConditionalGeneration
    torch.manual_seed(seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    proc = AutoProcessor.from_pretrained("facebook/musicgen-small")
    m = MusicgenForConditionalGeneration.from_pretrained("facebook/musicgen-small").to(dev)
    sr = m.config.audio_encoder.sampling_rate; fps = m.config.audio_encoder.frame_rate
    out = None
    while out is None or len(out) / sr < dur:
        need = min(CHUNK, dur - (0 if out is None else len(out) / sr) + 2.5)
        if out is None:
            inp = proc(text=[prompt], padding=True, return_tensors="pt").to(dev); tail = 0
        else:  # continue from the last 5 s so the second chunk follows the first
            tail = 5.0; inp = proc(audio=out[-int(tail * sr):], sampling_rate=sr, text=[prompt], padding=True, return_tensors="pt").to(dev)
        with torch.no_grad():
            w = m.generate(**inp, do_sample=True, guidance_scale=3.0, max_new_tokens=int((need + tail) * fps))[0, 0].cpu().numpy()
        out = w if out is None else np.concatenate([out[:-int(tail * sr)], w])
    return out.astype(np.float32), sr

def code_bed(prompt, dur, seed, sr=32000):
    """Fallback: soft pad chords + pulse, generated in code (no licence questions)."""
    rng = np.random.default_rng(seed); t = np.arange(int(dur * sr)) / sr
    roots = [57, 53, 60, 55]; out = np.zeros_like(t); bar = 4.0
    for k, r in enumerate(roots * int(dur / bar / 4 + 2)):
        a = k * bar
        if a > dur: break
        m = (t >= a) & (t < a + bar + 1.5); env = np.clip((t[m] - a) / 0.8, 0, 1) * np.clip((a + bar + 1.5 - t[m]) / 1.5, 0, 1)
        for n in (r, r + 3 if k % 2 else r + 4, r + 7, r + 12):
            f = 440 * 2 ** ((n - 69) / 12)
            out[m] += env * (np.sin(2 * np.pi * f * t[m]) + 0.3 * np.sin(2 * np.pi * 2 * f * t[m] + 0.5)) * 0.08
    pulse = (np.sin(2 * np.pi * t * 1.5) > 0.97).astype(float)
    out += np.convolve(pulse * rng.normal(0, 1, len(t)), np.exp(-np.arange(400) / 60), "same") * 0.02
    return out.astype(np.float32), sr

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("prompt"); ap.add_argument("seconds", type=float); ap.add_argument("out")
    ap.add_argument("--engine", default="auto", choices=["auto", "mlx", "torch", "code"]); ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args(); t0 = time.time()
    order = {"auto": (["mlx"] if platform.system() == "Darwin" and platform.machine() == "arm64" else []) + ["torch", "code"],
             "mlx": ["mlx", "code"], "torch": ["torch", "code"], "code": ["code"]}[a.engine]
    for eng in order:
        try:
            w, sr = {"mlx": mlx_gen, "torch": torch_gen, "code": code_bed}[eng](a.prompt, a.seconds, a.seed); break
        except Exception as e:
            print(f"{eng} failed: {e}", file=sys.stderr)
    w = fade(w[:int(a.seconds * sr)], sr); w = w / max(np.abs(w).max(), 1e-6) * 0.8
    sf.write(a.out, w, sr); print(f"{a.out}: {len(w)/sr:.1f} s via {eng} in {time.time()-t0:.0f} s")
