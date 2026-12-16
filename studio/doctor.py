"""studio doctor: what this machine has, which backends it will use, and (with --bench) how fast they are."""
import time
from . import hw


def run(bench=False):
    d = hw.get(refresh=True)
    gpu = d["nvidia"]["name"] + f" ({d['nvidia']['vram_gb']} GB)" if d["nvidia"] else ("Apple GPU (unified memory)" if d["apple_silicon"] else "none found")
    print(f"system      {d['os']} {d['arch']}, {d['cores']} cores, {d['ram_gb']} GB RAM, GPU: {gpu}")
    print(f"voice       {d['tts']}   (Maya 2 Native; kokoro = last resort)")
    print(f"music       {d['music']}   (Stable Audio 3 small; MiniMax Music 3 {'available' if d['minimax_ok'] else 'not on this machine'})")
    print(f"transcribe  {d['stt']}")
    print(f"renderers   ffmpeg {'yes' if d['ffmpeg'] else 'MISSING'} | node {'yes' if d['node'] else 'MISSING'} | "
          f"sculta {'yes' if d.get('sculta') else 'no (3D models: run setup.sh)'} | manim {'yes' if d['manim'] else 'no'} | playwright {'yes' if d['playwright'] else 'no'}")
    for k, v in d.get("bench", {}).items():
        print(f"measured    {k}: {v}")
    if not bench:
        return d
    from .audio import voice, music
    import numpy as np
    try:
        eng, used = voice.engine("auto", None, None, "en")
        t = time.time(); w = eng.say("This is a short speed test for the voice.", "en", 0); secs = len(w) / eng.sr
        rtf = (time.time() - t) / max(0.1, secs)
        hw.remember("voice_rtf", f"{used} {rtf:.2f}x real time")
        print(f"voice bench {used}: {rtf:.2f}x real time")
    except Exception as e:
        print("voice bench failed:", e)
    try:
        g, used = music.generator("stable-audio")
        t = time.time(); g.gen("calm piano, 90 BPM", 10); rtf = (time.time() - t) / 10
        hw.remember("music_rtf", f"{used} {rtf:.2f}x real time")
        print(f"music bench {used}: {rtf:.2f}x real time")
    except Exception as e:
        print("music bench failed:", e)
    return d
