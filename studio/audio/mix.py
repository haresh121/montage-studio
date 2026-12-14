"""Mix voice + score + sound effects -> audio/mix.wav (stereo 48 kHz, -14 LUFS, peaks under -1.5 dBTP).

Music sits about 16 dB under the voice while someone speaks and comes up ~6 dB in the gaps.
cues.json: [{"id": "whoosh-fast-soft", "t": 3.2, "gain": 0.3}] - t is when the sound's sync point lands.
Sound ids come from the CC0 kit (@fastmotion/sfx) in ~/.montage-studio/sfxkit; a cue may also give "file".
"""
import json, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf

from .. import hw
from ..project import Project

SR = 48000
SFX = hw.HOME / "sfxkit"


def load(p, ch=1):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy().reshape(-1, ch)


def env(x, win=0.12):
    k = int(win * SR)
    return np.sqrt(np.convolve(x ** 2, np.ones(k) / k, "same"))


def measure(p):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(p), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    i = float(r[r.rindex("I:"):].split()[1])
    tp = float(r[r.rindex("Peak:"):].split()[1]) if "Peak:" in r else 0.0
    return i, tp


def run(proj, cues=None, target=-14.0, music_db=-22.0):
    P = Project(proj)
    A = P.p("audio")
    n = int(P.end * SR)
    out = np.zeros((n, 2), np.float32)
    v = load(A / "voice.wav")[:, 0] if (A / "voice.wav").exists() else np.zeros(n, np.float32)
    vv = np.zeros(n, np.float32); vv[:min(n, len(v))] = v[:n]
    out += vv[:, None]
    if (A / "music.wav").exists():
        m = load(A / "music.wav", 2)
        mm = np.zeros((n, 2), np.float32); mm[:min(n, len(m))] = m[:n]
        mm /= max(np.abs(mm).max(), 1e-6)
        speak = np.clip(env(vv) / 0.03, 0, 1)
        k = int(0.25 * SR); speak = np.convolve(speak, np.ones(k) / k, "same")
        out += mm * (10 ** ((music_db + 6 * (1 - speak)) / 20)).astype(np.float32)[:, None]
    cf = Path(cues) if cues else A / "cues.json"
    if cf.exists():
        meta = {}
        if (SFX / "sounds.json").exists():
            meta = {s["id"]: s for s in json.loads((SFX / "sounds.json").read_text())["sounds"]}
        for c in json.loads(cf.read_text()):
            s = meta.get(c.get("id"))
            path = Path(c["file"]) if c.get("file") else (SFX / s["file"] if s else None)
            if not path or not path.exists():
                print("  unknown sound", c.get("id") or c.get("file")); continue
            x = load(path, 2); x = x / max(np.abs(x).max(), 1e-6) * c.get("gain", 0.3)
            st = int((c["t"] - (s["sync"]["at"] if s else 0)) * SR)
            if st < 0:
                x = x[-st:]; st = 0
            e = min(n, st + len(x)); out[st:e] += x[:e - st]
    sf.write(A / "premix.wav", out, SR)
    g = target - measure(A / "premix.wav")[0]
    for _ in range(4):  # limiter shaves loudness; a few passes land within ~0.3 LU
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(A / "premix.wav"), "-af",
                        f"acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,volume={g:.2f}dB,"
                        "alimiter=limit=0.8:attack=3:release=60:level=disabled", "-ar", str(SR), str(A / "mix.wav")], check=True)
        lufs, tp = measure(A / "mix.wav")
        if abs(lufs - target) < 0.3:
            break
        g += target - lufs
    print(f"mix.wav {n / SR:.1f}s  {lufs:.1f} LUFS  peak {tp:.1f} dBTP")
    return lufs, tp
