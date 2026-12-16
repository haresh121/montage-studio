"""Machine check: picks the fastest local backend for voice, music and transcription.

Mac (Apple Silicon)  -> mlx-audio, 4-bit models
NVIDIA               -> ONNX Runtime CUDA (voice), torch CUDA (music)
Windows, other GPU   -> ONNX Runtime DirectML (voice), torch CPU (music)
CPU only             -> ONNX Runtime CPU (voice), torch CPU (music, slow) or music library
Result cached in ~/.montage-studio/hw.json; `studio doctor` refreshes it.
"""
import json, os, platform, shutil, subprocess
from pathlib import Path

HOME = Path(os.environ.get("MONTAGE_HOME", Path.home() / ".montage-studio"))
CACHE = HOME / "hw.json"


def _has(mod):
    try:
        __import__(mod)
        return True
    except Exception:
        return False


def _nvidia():
    if not shutil.which("nvidia-smi"):
        return None
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=10).stdout.strip().splitlines()
        name, mem = out[0].split(",")
        return {"name": name.strip(), "vram_gb": round(int(mem) / 1024, 1)}
    except Exception:
        return None


def _ram_gb():
    try:
        if platform.system() == "Darwin":
            return round(int(subprocess.check_output(["sysctl", "-n", "hw.memsize"])) / 2**30, 1)
        if platform.system() == "Windows":
            import ctypes
            class M(ctypes.Structure):
                _fields_ = [("l", ctypes.c_ulong), ("m", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in
                            ("tp", "ap", "tpf", "apf", "tv", "av", "ae")]
            m = M(); m.l = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return round(m.tp / 2**30, 1)
        return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30, 1)
    except Exception:
        return None


def detect():
    sysname, arch = platform.system(), platform.machine().lower()
    apple = sysname == "Darwin" and arch in ("arm64", "aarch64")
    nv = _nvidia()
    ort_providers = []
    if _has("onnxruntime"):
        import onnxruntime as ort
        ort_providers = ort.get_available_providers()
    d = dict(os=sysname, arch=arch, apple_silicon=apple, nvidia=nv, ram_gb=_ram_gb(), cores=os.cpu_count(),
             ort_providers=ort_providers, mlx_audio=_has("mlx_audio"), sculta=_sculta(),
             node=shutil.which("node"), ffmpeg=shutil.which("ffmpeg"), manim=_has("manim"), playwright=_has("playwright"))
    # voice: Maya 2 everywhere it can run; Kokoro only as a last resort
    if apple and d["mlx_audio"]:
        d["tts"] = "mlx"
    elif "CUDAExecutionProvider" in ort_providers:
        d["tts"] = "onnx-cuda"
    elif "DmlExecutionProvider" in ort_providers:
        d["tts"] = "onnx-dml"
    elif ort_providers:
        d["tts"] = "onnx-cpu"  # assumption: works but slow (several x real time); doctor measures it
    else:
        d["tts"] = "kokoro"
    # music: Stable Audio 3 small via mlx on Mac, torch elsewhere; MiniMax only where it fits
    d["music"] = "mlx" if apple and d["mlx_audio"] else ("onnx-q4-cuda" if nv else "onnx-q4")
    d["minimax_ok"] = bool((apple and (d["ram_gb"] or 0) >= 32) or (nv and nv["vram_gb"] >= 24))  # assumption: 4-bit MLX needs ~32 GB unified memory
    d["stt"] = "mlx" if apple and d["mlx_audio"] else "faster-whisper"
    return d


def _sculta():
    """Sculta CLI (3D modelling -> GLB for three.js scenes): $SCULTA, PATH, ~/.montage-studio/bin, ~/src/sculta build."""
    if os.environ.get("SCULTA"):
        return os.environ["SCULTA"]
    p = shutil.which("sculta")
    if p:
        return p
    exe = ".exe" if os.name == "nt" else ""
    for c in (HOME / "bin" / f"sculta{exe}", HOME / "sculta" / "target" / "release" / f"sculta{exe}",
              Path.home() / "src" / "sculta" / "target" / "release" / f"sculta{exe}"):
        if c.exists():
            return str(c)
    return None


def get(refresh=False):
    if CACHE.exists() and not refresh:
        try:
            return json.loads(CACHE.read_text())
        except Exception:
            pass
    d = detect()
    HOME.mkdir(parents=True, exist_ok=True)
    old = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    d["bench"] = old.get("bench", {})
    CACHE.write_text(json.dumps(d, indent=1))
    return d


def remember(key, value):
    d = get()
    d.setdefault("bench", {})[key] = value
    CACHE.write_text(json.dumps(d, indent=1))
