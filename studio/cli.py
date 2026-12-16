"""studio - command line for montage-studio. Claude drives it; you can too.

  studio doctor                         check this machine, pick backends, measure speed
  studio setup-models [--voice] [--music] [--minimax]   download/convert models (4-bit on Mac)
  studio new PROJ --pipeline explainer [--profile shorts] [--lang en]
  studio pipelines                      list pipelines and what they make
  studio voice PROJ [--profile NAME] [--voice Siddhant] [--engine auto|mlx|onnx|kokoro] [--lines 3,5]
  studio voice-profile add NAME CLIP [--lang en] | list | line [--lang hi]
  studio music-plan PROJ [--base "..."] [--key "D minor"] [--bpm 90]
  studio music PROJ [--source stable-audio|minimax|library|none]
  studio mix PROJ
  studio research ...                   images/news/stock/video search, get, cut, credits (see studio research -h)
  studio models PROJ [--only gear]     Sculta 3D models: models/*.sculta -> assets/models/*.glb (+ .png preview)
  studio clips PROJ [--only s3]         render non-HTML scenes (three.js + Sculta models, engines, Manim, footage)
  studio frames PROJ                    style frames: one still per scene -> PROJ/styleframes.jpg
  studio render PROJ [--quality draft|looks|delivery]
  studio review PROJ                    checks on the final video -> PROJ/renders/review.md
  studio thumb PROJ "TEXT" [--at 3.2 | --bg ASSET]
  studio localize PROJ --lang hi        copy the project for another language (script to translate)
  studio check PROJ                     timeline lint: words heard, dead air, safe area
  studio cut SRC --transcript | --name PROJ [--clip a,b]   footage -> talking-head / clip-factory project
"""
import argparse, json, shutil, sys
from pathlib import Path


def main(argv=None):
    _run(sys.argv[1:] if argv is None else argv)
    return 0


def _run(argv):
    if argv[:1] == ["research"]:
        from .research import images
        return images.main(argv[1:])
    ap = argparse.ArgumentParser(prog="studio", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("doctor").add_argument("--bench", action="store_true")
    s = sp.add_parser("setup-models")
    for k in ("voice", "music", "minimax", "all"):
        s.add_argument(f"--{k}", action="store_true")
    s = sp.add_parser("new"); s.add_argument("proj"); s.add_argument("--pipeline", default="explainer")
    s.add_argument("--profile", default="shorts"); s.add_argument("--lang", default="en"); s.add_argument("--title", default="")
    sp.add_parser("pipelines")
    s = sp.add_parser("voice"); s.add_argument("proj"); s.add_argument("--profile"); s.add_argument("--voice")
    s.add_argument("--engine", default="auto"); s.add_argument("--lines")
    s = sp.add_parser("voice-profile"); s.add_argument("action", choices=["add", "list", "line"]); s.add_argument("name", nargs="?")
    s.add_argument("clip", nargs="?"); s.add_argument("--lang", default="en")
    s = sp.add_parser("music-plan"); s.add_argument("proj"); s.add_argument("--base"); s.add_argument("--key"); s.add_argument("--bpm", type=int)
    s = sp.add_parser("music"); s.add_argument("proj"); s.add_argument("--source"); s.add_argument("--seed", type=int, default=0)
    s = sp.add_parser("mix"); s.add_argument("proj")
    s = sp.add_parser("models"); s.add_argument("proj"); s.add_argument("--only")
    s = sp.add_parser("clips"); s.add_argument("proj"); s.add_argument("--only")
    s = sp.add_parser("frames"); s.add_argument("proj")
    s = sp.add_parser("render"); s.add_argument("proj"); s.add_argument("--quality", default="looks"); s.add_argument("--start", type=float); s.add_argument("--end", type=float)
    s = sp.add_parser("review"); s.add_argument("proj")
    s = sp.add_parser("thumb"); s.add_argument("proj"); s.add_argument("text"); s.add_argument("--at", type=float); s.add_argument("--bg")
    s = sp.add_parser("localize"); s.add_argument("proj"); s.add_argument("--lang", required=True)
    s = sp.add_parser("check"); s.add_argument("proj")
    s = sp.add_parser("cut"); s.add_argument("src"); s.add_argument("--transcript", action="store_true"); s.add_argument("--name")
    s.add_argument("--clip"); s.add_argument("--profile", default="shorts"); s.add_argument("--lang", default="en"); s.add_argument("--keep-pauses", action="store_true")
    a = ap.parse_args(argv)

    if a.cmd == "doctor":
        from .doctor import run; return run(a.bench)
    if a.cmd == "setup-models":
        from .models import setup; return setup(a.voice or a.all, a.music or a.all, a.minimax)
    if a.cmd == "new":
        from .project import new
        d = new(a.proj, a.pipeline, a.profile, a.lang, a.title)
        print(f"new {a.pipeline} project at {d} - read pipelines/{a.pipeline}.yaml and DIRECTOR.md")
        return
    if a.cmd == "pipelines":
        import yaml
        root = Path(__file__).resolve().parents[1] / "pipelines"
        for f in sorted(root.glob("*.yaml")):
            m = yaml.safe_load(f.read_text(encoding="utf-8"))
            print(f"{f.stem:22} {m.get('summary', '')}")
        return
    if a.cmd == "voice":
        from .audio import voice
        only = {int(x) - 1 for x in a.lines.split(",")} if a.lines else None
        return voice.run(a.proj, a.engine, a.voice, a.profile, only=only)
    if a.cmd == "voice-profile":
        from .audio import voice
        if a.action == "list":
            return voice.list_profiles()
        if a.action == "line":
            print(voice.READ_LINE.get(a.lang, voice.READ_LINE["en"])); return
        if not (a.name and a.clip):
            sys.exit("usage: studio voice-profile add NAME CLIP [--lang en]")
        return voice.add_profile(a.name, a.clip, a.lang)
    if a.cmd == "music-plan":
        from .audio import music; return music.make_plan(a.proj, a.base, a.key, a.bpm)
    if a.cmd == "music":
        from .audio import music; return music.run(a.proj, a.source, a.seed)
    if a.cmd == "mix":
        from .audio import mix; return mix.run(a.proj)
    if a.cmd == "models":
        from .project import Project
        from .render import clips
        n = clips.models(Project(a.proj), force=True, only=a.only.split(",") if a.only else None)
        print(f"{n} model(s) built"); return
    if a.cmd == "clips":
        from .render import clips; return clips.run(a.proj, a.only)
    if a.cmd == "frames":
        from .review.checks import styleframes; return styleframes(a.proj)
    if a.cmd == "render":
        from .compose import hyperframes; return hyperframes.render(a.proj, a.quality, start=a.start, end=a.end)
    if a.cmd == "review":
        from .review.checks import review; return review(a.proj)
    if a.cmd == "thumb":
        from .review.checks import thumbnail; return thumbnail(a.proj, a.text, a.at, a.bg)
    if a.cmd == "localize":
        from .project import Project
        P = Project(a.proj)
        dst = P.dir.parent / f"{P.dir.name}_{a.lang}"
        dst.mkdir(exist_ok=True)
        for sub in ("assets", "research", "clips"):
            if P.p(sub).exists() and not (dst / sub).exists():
                shutil.copytree(P.p(sub), dst / sub)
        for f in ("credits.json", "factsheet.json"):
            if P.p(f).exists():
                shutil.copy2(P.p(f), dst / f)
        d = json.loads(P.file.read_text(encoding="utf-8"))
        d["language"] = a.lang
        d["script_source"] = d["script"]
        d["title"] = d.get("title", "") + f" ({a.lang})"
        (dst / "project.json").write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
        (dst / "audio").mkdir(exist_ok=True)
        print(f"{dst}: translate 'script' line by line (keep the same number of lines, keep *emphasis*), and any on-screen "
              f"text in blocks; then run voice -> music -> mix -> render. Scene 'at' words must be the translated words.")
        return
    if a.cmd == "cut":
        from . import cut
        if a.transcript:
            return cut.transcript(a.src, a.lang)
        return cut.make(a.src, a.name or Path(a.src).stem + "_cut", a.clip, a.profile, a.lang, a.keep_pauses)
    if a.cmd == "check":
        from .review.checks import lint; return lint(a.proj)


if __name__ == "__main__":
    main()
