#!/usr/bin/env python3
"""Build the code to paste into the Blender connection's execute_blender_code tool (when Blender runs on another
machine, e.g. the user's Mac, and only the connection reaches it). The code writes the kit, runner, story and
audio/lines.json into REMOTE_DIR on that machine and starts a SEPARATE background Blender process
(blender -b --factory-startup ...), so the user's open Blender file is never touched. It returns the pid and paths.

  mcp_payload.py launch STORY.py PROJECT_DIR REMOTE_DIR [-- extra run.py args]   > payload.py
  mcp_payload.py start REMOTE_DIR KIT_DIR [-- extra run.py args]                  > start.py   (files already copied)
  mcp_payload.py status REMOTE_DIR                                                > status.py
  mcp_payload.py encode REMOTE_DIR [FFMPEG]                                       > encode.py   (frames -> clean.mp4 next to them)
REMOTE_DIR example: ~/Movies/TabletopShorts/pencil   (expanded on the Blender machine)
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent

def launch(story, proj, remote, extra):
    files = {"minikit.py": (HERE / "minikit.py").read_text(), "figkit.py": (HERE / "figkit.py").read_text(), "run.py": (HERE / "run.py").read_text(),
             "story.py": Path(story).read_text(), "audio/lines.json": (Path(proj) / "audio" / "lines.json").read_text(), "audio/talk.json": (Path(proj) / "audio" / "talk.json").read_text() if (Path(proj) / "audio" / "talk.json").exists() else "{}"}
    return f'''import os, json, subprocess, bpy
R = os.path.expanduser({remote!r}); FILES = {json.dumps(files)}
for k, v in FILES.items():
    p = os.path.join(R, k); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(v)
log = open(os.path.join(R, "render.log"), "w")
p = subprocess.Popen([bpy.app.binary_path, "-b", "--factory-startup", "-P", os.path.join(R, "run.py"), "--",
                      os.path.join(R, "story.py"), R] + {extra!r}, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
open(os.path.join(R, "pid.txt"), "w").write(str(p.pid))
result = {{"pid": p.pid, "dir": R, "blender": bpy.app.binary_path}}
'''

def start(remote, kit, extra):
    """Kit + story + lines.json already copied (device_commit_files) - just start the detached background render."""
    return f'''import os, subprocess, bpy
R = os.path.expanduser({remote!r}); KIT = os.path.expanduser({kit!r})
log = open(os.path.join(R, "render.log"), "w")
p = subprocess.Popen([bpy.app.binary_path, "-b", "--factory-startup", "-P", os.path.join(KIT, "run.py"), "--",
                      os.path.join(R, "story.py"), R] + {extra!r}, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
open(os.path.join(R, "pid.txt"), "w").write(str(p.pid)); result = {{"pid": p.pid}}
'''

def status(remote):
    return f'''import os
R = os.path.expanduser({remote!r}); pid = int(open(os.path.join(R, "pid.txt")).read())
try: os.kill(pid, 0); alive = True
except OSError: alive = False
pr = os.path.join(R, "frames", "progress.txt"); log = open(os.path.join(R, "render.log")).read()
result = {{"running": alive, "progress": open(pr).read() if os.path.exists(pr) else "starting", "done": "DONE" in log,
           "errors": [l for l in log.splitlines() if "Error" in l or "Traceback" in l][-5:]}}
'''

def encode(remote, ff):
    return f'''import os, subprocess, glob
R = os.path.expanduser({remote!r}); fr = sorted(glob.glob(os.path.join(R, "frames", "f*.jpg")))
FF = {ff!r}
lst = os.path.join(R, "frames", "list.txt"); open(lst, "w").write("".join(f"file '{{f}}'\\nduration 0.0333333\\n" for f in fr))
r = subprocess.run([FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-r", "30", "-c:v", "libx264", "-crf", "12",
                    "-preset", "veryfast", "-pix_fmt", "yuv420p", os.path.join(R, "clean.mp4")], capture_output=True, text=True)
result = {{"frames": len(fr), "clean": os.path.join(R, "clean.mp4"), "ok": r.returncode == 0, "err": r.stderr[-400:]}}
'''

if __name__ == "__main__":
    a = sys.argv[1:]; extra = a[a.index("--") + 1:] if "--" in a else []; a = a[:a.index("--")] if "--" in a else a
    if a[0] == "launch": print(launch(a[1], a[2], a[3], extra))
    elif a[0] == "start": print(start(a[1], a[2], extra))
    elif a[0] == "status": print(status(a[1]))
    elif a[0] == "encode": print(encode(a[1], a[2] if len(a) > 2 else "ffmpeg"))
