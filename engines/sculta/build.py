#!/usr/bin/env python3
"""Build a folder's Sculta models into GLB files that three.js scenes load.

  python3 engines/sculta/build.py DIR [--only NAME[,NAME]] [--out assets/models] [--no-preview]

Every DIR/models/<name>.sculta (Sculta-Pipe, Z-up, metres) is evaluated with --strict --scene into
DIR/<out>/<name>.glb (Y-up glTF, ready for GLTFLoader) plus a 4-view preview DIR/<out>/<name>.png to check it alone.
A model that is not watertight (WT!=ok or NM>0) fails the build: fix the script, never pass --no-strict.
Scripts may load() a .glb/.obj/.stl that sits inside DIR.

The sculta binary is found in this order: $SCULTA, `sculta` on PATH, ~/.montage-studio/bin/sculta,
~/src/sculta/target/release/sculta, then `npx -y sculta-3d` (WASM, needs Node 18+).
Language reference: `sculta spec` (and `sculta spec --topic deform|curves|uv|remesh|scene`), or .agents/skills/sculta/SKILL.md.
"""
import argparse, os, re, shutil, subprocess, sys
from pathlib import Path

HOME = Path.home()
EXE = ".exe" if os.name == "nt" else ""
CANDIDATES = [Path(os.environ.get("MONTAGE_HOME", HOME / ".montage-studio")) / "bin" / f"sculta{EXE}",
              HOME / ".montage-studio" / "sculta" / "target" / "release" / f"sculta{EXE}",
              HOME / "src" / "sculta" / "target" / "release" / f"sculta{EXE}"]


def find():
    """The command (list) that runs the sculta CLI, or None."""
    env = os.environ.get("SCULTA")
    if env:
        return env.split()
    p = shutil.which("sculta")
    if p:
        return [p]
    for c in CANDIDATES:
        if c.exists():
            return [str(c)]
    if shutil.which("npx"):
        return ["npx", "-y", "sculta-3d"]
    return None


def version(cmd=None):
    cmd = cmd or find()
    if not cmd:
        return None
    try:
        r = subprocess.run(cmd + ["--version"], capture_output=True, text=True, timeout=120)
        return r.stdout.strip() or None
    except Exception:
        return None


def build_one(cmd, src, out_dir, preview=True):
    out_dir.mkdir(parents=True, exist_ok=True)
    glb = out_dir / f"{src.stem}.glb"
    args = cmd + ["eval", "--strict", "--scene", "--fs-root", str(src.parent.parent), "--out", str(glb)]
    if preview:
        args += ["--render", str(out_dir / f"{src.stem}.png"), "--view", "quad"]
    r = subprocess.run(args + [str(src)], capture_output=True, text=True, cwd=str(src.parent.parent))
    text = (r.stdout + r.stderr).strip()
    bad = r.returncode != 0 or re.search(r"WT=(?!ok)", text) or re.search(r"NM=[1-9]", text)
    return (not bad), glb, text


def build(folder, only=None, out="assets/models", preview=True, quiet=False):
    folder = Path(folder).resolve()
    srcs = sorted((folder / "models").glob("*.sculta"))
    if only:
        keep = set(only)
        srcs = [s for s in srcs if s.stem in keep]
    if not srcs:
        print(f"no models/*.sculta in {folder}")
        return 0
    cmd = find()
    if not cmd:
        sys.exit("Sculta not found: run setup.sh, or set SCULTA=/path/to/sculta (or install Node 18+ for npx sculta-3d)")
    fails = 0
    for s in srcs:
        ok, glb, text = build_one(cmd, s, folder / out, preview)
        parts = [l.strip() for l in text.splitlines() if l.strip().startswith("- ")]
        print(f"{'ok  ' if ok else 'FAIL'} {s.name} -> {glb.relative_to(folder)}" + ("" if quiet else "".join(f"\n       {p}" for p in parts)))
        if not ok:
            fails += 1
            print("\n".join("       " + l for l in text.splitlines()[-12:]))
    return fails


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default="assets/models")
    ap.add_argument("--no-preview", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    fails = build(a.dir, [x for x in a.only.split(",") if x] or None, a.out, not a.no_preview, a.quiet)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
