"""studio setup-models: get the voice and music models for this machine (4-bit where the platform allows).

Mac (Apple Silicon, mlx-audio):
  voice  maya-research/maya2-native   -> converted to 4-bit at ~/.montage-studio/models/maya2-native-4bit, then tested;
                                          if the 4-bit voice fails the test, the full model is used instead
  music  mlx-community/stable-audio-3-small-music -> 4-bit conversion (kept only if it passes)
  --minimax  mlx-community/MiniMax-Music3-4bit (large; 32 GB+ Macs)
Windows / Linux (ONNX Runtime):
  voice  moonbox-dev/maya2-native-ONNX (fp16; CUDA, DirectML or CPU)
  music  lsb/stable-audio-3-small-music-onnx (4-bit, MatMulNBits)
Both: CC0 sound effects kit (@fastmotion/sfx) into ~/.montage-studio/sfxkit.
"""
import shutil, subprocess, sys, tarfile, tempfile
from pathlib import Path

from . import hw

M = hw.HOME / "models"


def _dl(repo, dst, patterns=None):
    from huggingface_hub import snapshot_download
    print(f"downloading {repo} ...")
    return snapshot_download(repo, local_dir=str(dst), allow_patterns=patterns)


def _mlx_convert(src, dst, bits=4):
    if dst.exists():
        return True
    r = subprocess.run([sys.executable, "-m", "mlx_audio.convert", "--hf-path", src, "--mlx-path", str(dst), "--quantize", "--q-bits", str(bits)])
    return r.returncode == 0 and dst.exists()


def sfxkit():
    dst = hw.HOME / "sfxkit"
    if (dst / "sounds.json").exists():
        return
    npm = "npm.cmd" if sys.platform == "win32" else "npm"
    with tempfile.TemporaryDirectory() as td:
        subprocess.run([npm, "pack", "@fastmotion/sfx", "--silent"], cwd=td, check=True, capture_output=True)
        tgz = next(Path(td).glob("fastmotion-sfx-*.tgz"))
        with tarfile.open(tgz) as t:
            t.extractall(td, filter="data")
        shutil.copytree(Path(td) / "package", dst)
    print("sound effects kit ready")


def setup(voice=True, music=True, minimax=False):
    h = hw.get(refresh=True)
    M.mkdir(parents=True, exist_ok=True)
    mac = h["apple_silicon"] and h["mlx_audio"]
    if voice:
        if mac:
            ok = _mlx_convert("maya-research/maya2-native", M / "maya2-native-4bit")
            if ok and not _voice_ok():
                print("4-bit Maya 2 failed the listening test (Whisper match) - keeping the full-precision model")
                shutil.rmtree(M / "maya2-native-4bit", ignore_errors=True)
        else:
            _dl("moonbox-dev/maya2-native-ONNX", M / "maya2-onnx", ["fp16/*", "LICENSE", "NOTICE"])
    if music:
        if mac:
            if not _mlx_convert("mlx-community/stable-audio-3-small-music", M / "stable-audio-3-small-music-4bit"):
                print("4-bit music conversion not available - using mlx-community/stable-audio-3-small-music as is")
        else:
            _dl("lsb/stable-audio-3-small-music-onnx", M / "sa3-small-music-onnx")
    if minimax:
        if mac and h["minimax_ok"]:
            _dl("mlx-community/MiniMax-Music3-4bit", M / "MiniMax-Music3-4bit")
        else:
            print("MiniMax Music 3 is set up only on Apple Silicon Macs with 32 GB+ memory")
    sfxkit()
    yn = M / "face_detection_yunet_2023mar.onnx"
    if not yn.exists():
        import urllib.request
        urllib.request.urlretrieve("https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx", yn)
    print("models ready in", M)


def _voice_ok():
    """Generate one line with the 4-bit voice and check Whisper hears the right words."""
    try:
        from .audio import voice
        import soundfile as sf
        eng = voice.MayaMLX("Siddhant", None, "en")
        text = "Every morning I walk past the old bakery on the corner."
        w = eng.say(text, "en", 0)
        f = hw.HOME / "tmp_voicetest.wav"; sf.write(f, w, eng.sr)
        r = voice.match_ratio(text, voice.transcribe_words(f, "en"))
        print(f"4-bit voice test: word match {r:.2f}")
        return r >= 0.85
    except Exception as e:
        print("voice test failed:", e)
        return False
