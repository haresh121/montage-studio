// three.js scene clip renderer (headless Chrome via puppeteer-core, software GL if no GPU).
//   node render_scene.mjs SCENE.js OUT_DIR W H FPS DUR T0 [CUES_JSON]
// SCENE.js: export function init(THREE, ctx) { ...build...; return (t) => {...animate at t seconds (clip time)...} }
// ctx = {scene, camera, renderer, W, H, fps, dur, t0, cues, anchors}. Deterministic: use t, never clocks or Math.random.
//   cues    {name: project seconds} from the project/scene "cues" (word refs like "propeller#1"); compare with T = ctx.t0 + t.
//   anchors fill it with {name: Object3D | Vector3 | (t) => Vector3}; their screen positions are written per frame to
//           OUT_DIR/anchors.json so HTML labels, arrows and gauges can follow parts of the 3D model.
// Helpers for build-up scenes: import * as K from "/kit3d.js" (engines/threejs/kit3d.js).
// Sculta models: models/<name>.sculta -> assets/models/<name>.glb (studio models PROJ); in a scene
//   const gear = await K.glb(THREE, "assets/models/gear.glb")   (paths are relative to the project folder).
// three.js addons import as "three/addons/..." (node_modules/three/examples/jsm).
import http from "node:http"; import fs from "node:fs"; import path from "node:path"; import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1")), "..", "..");
const puppeteer = require(path.join(ROOT, "node_modules", "puppeteer-core"));
const [scenePath, out, W, H, fps, dur, t0, cuesJson] = process.argv.slice(2);
const cues = cuesJson ? JSON.parse(cuesJson) : {};
const three = path.join(ROOT, "node_modules", "three", "build", "three.module.js");
const page_html = `<!doctype html><html><body style="margin:0;background:#000"><script type="importmap">{"imports":{"three":"/three.js","three/addons/":"/addons/"}}</script>
<script type="module">import * as THREE from "three"; import {init} from "/scene.js";
const W=${W},H=${H}; const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true}); renderer.setSize(W,H); renderer.setPixelRatio(1);
renderer.outputColorSpace=THREE.SRGBColorSpace; renderer.toneMapping=THREE.ACESFilmicToneMapping; renderer.shadowMap.enabled=true;
document.body.appendChild(renderer.domElement); const scene=new THREE.Scene(); const camera=new THREE.PerspectiveCamera(38,W/H,0.1,500);
const anchors={}; const update=await init(THREE,{scene,camera,renderer,W,H,fps:${fps},dur:${dur},t0:${t0},cues:${JSON.stringify(cues)},anchors});
const v=new THREE.Vector3();
window.frame=(t)=>{update(t);scene.updateMatrixWorld(true);renderer.render(scene,camera);const a={};
  for(const [k,o] of Object.entries(anchors)){ if(typeof o==="function") v.copy(o(t)); else if(o.isVector3) v.copy(o); else o.getWorldPosition(v);
    v.project(camera); a[k]=[+((v.x+1)/2*W).toFixed(1),+((1-v.y)/2*H).toFixed(1)]; }
  return {img:renderer.domElement.toDataURL("image/jpeg",0.92),a};}; window.ready=true;</script></body></html>`;
const srv = http.createServer((q, r) => {
  const m = { "/": [page_html, "text/html"], "/three.js": [fs.readFileSync(three), "text/javascript"], "/scene.js": [fs.readFileSync(scenePath), "text/javascript"],
    "/kit3d.js": [fs.readFileSync(path.join(ROOT, "engines", "threejs", "kit3d.js")), "text/javascript"] }[q.url.split("?")[0]];
  if (!m) {
    const u = decodeURIComponent(q.url.split("?")[0]);
    const lib = path.join(path.dirname(three), path.basename(u));           // three.module.js imports ./three.core.js
    const addon = u.startsWith("/addons/") ? path.join(ROOT, "node_modules", "three", "examples", "jsm", u.slice(8)) : null;
    const local = path.join(path.dirname(scenePath), u), proj = path.join(path.dirname(scenePath), "..", u);  // scene dir, then project dir
    const f = addon || (/^\/three\.[\w.]+\.js$/.test(u) && fs.existsSync(lib) ? lib : fs.existsSync(local) ? local : proj);
    if (fs.existsSync(f)) { if (f.endsWith(".js")) r.setHeader("Content-Type", "text/javascript"); r.end(fs.readFileSync(f)); return; }
    r.statusCode = 404; return r.end();
  }
  r.setHeader("Content-Type", m[1]); r.end(m[0]);
}).listen(0);
function cachedShell() {  // the headless Chrome that hyperframes / puppeteer downloaded, newest first
  const home = process.env.HOME || process.env.USERPROFILE || "";
  const out = [];
  for (const base of [path.join(home, ".cache", "hyperframes", "chrome", "chrome-headless-shell"), path.join(home, ".cache", "puppeteer", "chrome-headless-shell")]) {
    let vs = []; try { vs = fs.readdirSync(base); } catch { continue; }
    for (const v of vs) for (const d of (() => { try { return fs.readdirSync(path.join(base, v)); } catch { return []; } })())
      for (const n of ["chrome-headless-shell", "chrome-headless-shell.exe"]) { const p = path.join(base, v, d, n); if (fs.existsSync(p)) out.push([v.split("-").pop(), p]); }
  }
  const num = (v) => v.split(".").map((x) => x.padStart(6, "0")).join(".");
  return out.sort((a, b) => num(b[0]).localeCompare(num(a[0]))).map((x) => x[1]);
}
const exe = process.env.CHROME_PATH || ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "C:/Program Files/Google/Chrome/Application/chrome.exe", "/usr/bin/google-chrome", "/usr/bin/chromium", ...cachedShell()].find((p) => fs.existsSync(p));
if (!exe) { console.error("no Chrome found: set CHROME_PATH, or run `npx hyperframes doctor` once to download its headless Chrome"); process.exit(1); }
const b = await puppeteer.launch({ executablePath: exe, headless: true, args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--no-proxy-server"].concat(process.getuid && process.getuid() === 0 ? ["--no-sandbox"] : []) });
const pg = await b.newPage(); await pg.setViewport({ width: +W, height: +H });
pg.on("pageerror", (e) => console.error("page error:", e.message)); pg.on("console", (m) => m.type() === "error" && console.error("page:", m.text()));
await pg.goto(`http://127.0.0.1:${srv.address().port}/`); await pg.waitForFunction("window.ready === true", { timeout: 120000 });
const n = Math.round(+dur * +fps); const names = {};
for (let f = 0; f < n; f++) {
  const { img, a } = await pg.evaluate((t) => window.frame(t), f / +fps);
  fs.writeFileSync(path.join(out, `f${String(f).padStart(5, "0")}.jpg`), Buffer.from(img.split(",")[1], "base64"));
  for (const [k, p] of Object.entries(a)) (names[k] ||= []).push(p);
  if (f % 30 === 0) console.log(`frame ${f}/${n}`);
}
if (Object.keys(names).length) fs.writeFileSync(path.join(out, "anchors.json"), JSON.stringify({ fps: +fps, t0: +t0, names }));
await b.close(); srv.close();
