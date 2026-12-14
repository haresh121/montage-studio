"""Footage in -> project out (talking head, podcast cutdown, clip factory).

studio cut SRC.mp4 --transcript                       transcript with timestamps -> SRC.transcript.txt (Claude picks moments)
studio cut SRC.mp4 --name PROJ [--clip 61.5,118] [--profile shorts] [--lang en] [--keep-pauses]
    -> PROJ with assets/cut.mp4 (silences and fillers removed, jump cuts), audio/voice.wav + lines/words json,
       and one 'footage' scene per sentence group, alternating normal / punch-in crops on the speaker's face.
"""
import json, re, subprocess
from pathlib import Path
import numpy as np
import soundfile as sf

from .project import new as new_project
from .audio.voice import transcribe_words

FILLERS = {"um", "uh", "erm", "uhm", "hmm", "mm"}
SR = 48000


def _audio(src, a=None, b=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(a)] if a is not None else []) + ["-i", str(src)]
    cmd += (["-t", str(b - a)] if b is not None else []) + ["-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32)


def transcript(src, lang="en"):
    wav = Path(src).with_suffix(".tmp.wav")
    sf.write(wav, _audio(src), SR)
    words = transcribe_words(wav, lang); wav.unlink()
    lines, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[.!?]$", w[0]) or (cur and w[2] - cur[0][1] > 12):
            lines.append(cur); cur = []
    if cur:
        lines.append(cur)
    out = Path(src).with_suffix(".transcript.txt")
    out.write_text("\n".join(f"[{l[0][1]:7.2f} - {l[-1][2]:7.2f}] {' '.join(w[0] for w in l)}" for l in lines), encoding="utf-8")
    Path(src).with_suffix(".words.json").write_text(json.dumps(words), encoding="utf-8")
    print(out, f"{len(words)} words, {len(lines)} sentences")
    return out


def make(src, name, clip=None, profile="shorts", lang="en", keep_pauses=False, max_gap=0.35):
    src = Path(src).resolve()
    a, b = (float(x) for x in clip.split(",")) if clip else (0.0, None)
    wj = src.with_suffix(".words.json")
    words = json.loads(wj.read_text()) if wj.exists() else None
    if words is None:
        transcript(src, lang); words = json.loads(wj.read_text())
    words = [w for w in words if w[1] >= a - 0.05 and (b is None or w[2] <= b + 0.05)]
    # keep spans: speech with fillers dropped, gaps longer than max_gap shortened to max_gap
    keep = []
    for w in words:
        if re.sub(r"\W", "", w[0].lower()) in FILLERS:
            continue
        s, e = w[1] - 0.06, w[2] + 0.08
        if keep and (keep_pauses or s - keep[-1][1] <= max_gap):
            keep[-1][1] = e
        else:
            keep.append([s, e])
    P = new_project(name, "talking-head" if not clip else "clip-factory", profile, lang)
    (P / "assets").mkdir(exist_ok=True)
    # one cut video with jump cuts (video + audio stay in sync)
    parts = "".join(f"[0:v]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS[v{i}];[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS[a{i}];" for i, (s, e) in enumerate(keep))
    cat = "".join(f"[v{i}][a{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=1:a=1[v][a]"
    cut = P / "assets" / "cut.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-filter_complex", parts + cat, "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-g", "30", "-c:a", "aac", "-b:a", "192k", str(cut)], check=True)
    # remap word times onto the cut timeline
    offs, t, new_words = [], 0.0, []
    for s, e in keep:
        offs.append((s, e, t)); t += e - s
    for w in words:
        for s, e, o in offs:
            if s <= w[1] < e:
                new_words.append((w[0], o + w[1] - s, o + min(w[2], e) - s)); break
    # sentences -> script lines
    lines, cur = [], []
    for w in new_words:
        cur.append(w)
        if re.search(r"[.!?]$", w[0]):
            lines.append(cur); cur = []
    if cur:
        lines.append(cur)
    A = P / "audio"; A.mkdir(exist_ok=True)
    sf.write(A / "voice.wav", _audio(cut), SR)
    A.joinpath("lines.json").write_text(json.dumps([dict(i=i, text=" ".join(w[0] for w in l), s=round(l[0][1], 3), e=round(l[-1][2], 3))
                                                     for i, l in enumerate(lines)], indent=0), encoding="utf-8")
    A.joinpath("words.json").write_text(json.dumps([dict(w=w[0], s=round(w[1], 3), e=round(w[2], 3), line=i)
                                                     for i, l in enumerate(lines) for w in l], indent=0), encoding="utf-8")
    scenes, k = [], 0
    for i, l in enumerate(lines):
        if scenes and l[-1][2] - scenes[-1]["_s"] < 5.0:  # group short sentences into ~5 s scenes
            continue
        scenes.append(dict(id=f"s{k + 1}", line=i, renderer="footage", src="cut.mp4", sync=True, crop="face",
                           zoom=1.0 if k % 2 == 0 else 1.18, mood="curious", _s=l[0][1])); k += 1
    for s in scenes:
        s.pop("_s")
    d = json.loads((P / "project.json").read_text(encoding="utf-8"))
    d.update(script=[" ".join(w[0] for w in l) for l in lines], scenes=scenes, tail=0.3, style="bold-pop",
             captions={"style": "punch"}, music={"source": "library", "base": "light background beat"}, source_video=str(src))
    (P / "project.json").write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{P}: {t:.1f}s after cuts ({len(keep)} pieces, {len(lines)} sentences, {len(scenes)} scenes)")
    return P
