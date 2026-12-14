#!/usr/bin/env python3
"""Mix voice + MusicGen bed + CC0 sound effects -> mix.wav at -14 LUFS, true peak -1.5 dB.

  mix.py AUDIO_DIR [--music music.wav] [--cues cues.json] [--sfx SFX_KIT_DIR] [--dur SECONDS]

cues.json: [{"id": "whoosh-slow-soft", "t": 3.2, "gain": 0.35}]  t = when the sound's sync point lands.
Music sits ~16 dB under the voice while speaking and rises ~6 dB in gaps (ducking from the voice envelope).
"""
import argparse, json, subprocess
from pathlib import Path
import numpy as np, soundfile as sf
SR = 48000

def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

def env(x, win=0.12):
    k = int(win * SR); e = np.sqrt(np.convolve(x ** 2, np.ones(k) / k, "same"))
    return e

def main(a):
    d = Path(a.dir); v = load(d / "voice.wav")
    n = int((a.dur or len(v) / SR) * SR); out = np.zeros(n, np.float32); out[:min(n, len(v))] += v[:n]
    if a.music and Path(a.music).exists():
        m = load(a.music)
        if len(m) < n: m = np.tile(m, n // len(m) + 1)
        m = m[:n] / max(np.abs(m).max(), 1e-6)
        speak = np.clip(env(np.pad(v, (0, max(0, n - len(v))))[:n]) / 0.03, 0, 1)
        speak = np.convolve(speak, np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")  # smooth ducking
        gain = 10 ** ((-22 + 6 * (1 - speak)) / 20)  # -22 dBFS under speech, -16 in gaps (before loudnorm)
        out += m * gain.astype(np.float32)
    if a.cues and Path(a.cues).exists():
        meta = {s["id"]: s for s in json.load(open(Path(a.sfx) / "sounds.json"))["sounds"]}
        for c in json.load(open(a.cues)):
            s = meta.get(c["id"])
            if not s: print("unknown sfx", c["id"]); continue
            x = load(Path(a.sfx) / s["file"]); x = x / max(np.abs(x).max(), 1e-6) * c.get("gain", 0.35)
            st = int((c["t"] - s["sync"]["at"]) * SR)
            if st < 0: x = x[-st:]; st = 0
            e = min(n, st + len(x)); out[st:e] += x[:e - st]
    sf.write(d / "premix.wav", out, SR)
    # measure, then gain to -14 LUFS with a peak limiter (linear loudnorm stalls when speech peaks are high)
    def measure(p):
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
        return float(r[r.rindex("I:"):].split()[1])
    g = -14.0 - measure(d / "premix.wav")
    for _ in range(4):  # the limiter shaves loudness; a few correction passes land within ~0.3 LU
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(d / "premix.wav"), "-af",
                        f"acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,volume={g:.2f}dB,alimiter=limit=0.75:attack=3:release=60:level=disabled", "-ar", str(SR), str(d / "mix.wav")], check=True)
        g += -14.0 - measure(d / "mix.wav")
    print(f"mix.wav {n/SR:.1f} s")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("dir"); ap.add_argument("--music"); ap.add_argument("--cues")
    ap.add_argument("--sfx", default="sfxkit"); ap.add_argument("--dur", type=float); main(ap.parse_args())
