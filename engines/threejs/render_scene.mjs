// three.js scene clip renderer (headless Chrome via puppeteer-core, software GL if no GPU).
//   node render_scene.mjs SCENE.js OUT_DIR W H FPS DUR T0
// SCENE.js: export function init(THREE, ctx) { ...build...; return (t) => {...animate at t seconds...} }
// ctx = {scene, camera, renderer, W, H, fps, dur, t0}. Deterministic: use t, never clocks or Math.random.
import http from "node:http"; import fs from "node:fs"; import path from "node:path"; import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1")), "..", "..");
const puppeteer = require(path.join(ROOT, "node_modules", "puppeteer-core"));
const [scenePath, out, W, H, fps, dur, t0] = process.argv.slice(2);
const three = path.join(ROOT, "node_modules", "three", "build", "three.module.js");
const page_html = `<!doctype html><html><body style="margin:0;background:#000"><script type="importmap">{"imports":{"three":"/three.js"}}</script>
<script type="module">import * as THREE from "three"; import {init} from "/scene.js";
const W=${W},H=${H}; const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true}); renderer.setSize(W,H); renderer.setPixelRatio(1);
renderer.outputColorSpace=THREE.SRGBColorSpace; renderer.toneMapping=THREE.ACESFilmicToneMapping; renderer.shadowMap.enabled=true;
document.body.appendChild(renderer.domElement); const scene=new THREE.Scene(); const camera=new THREE.PerspectiveCamera(38,W/H,0.1,500);
const update=init(THREE,{scene,camera,renderer,W,H,fps:${fps},dur:${dur},t0:${t0}});
window.frame=(t)=>{update(t);renderer.render(scene,camera);return renderer.domElement.toDataURL("image/jpeg",0.92);}; window.ready=true;</script></body></html>`;
const srv = http.createServer((q, r) => {
  const m = { "/": [page_html, "text/html"], "/three.js": [fs.readFileSync(three), "text/javascript"], "/scene.js": [fs.readFileSync(scenePath), "text/javascript"] }[q.url.split("?")[0]];
  if (!m) {
    const u = decodeURIComponent(q.url.split("?")[0]);
    const lib = path.join(path.dirname(three), path.basename(u));           // three.module.js imports ./three.core.js
    const f = /^\/three\.[\w.]+\.js$/.test(u) && fs.existsSync(lib) ? lib : path.join(path.dirname(scenePath), u);
    if (fs.existsSync(f)) { if (f.endsWith(".js")) r.setHeader("Content-Type", "text/javascript"); r.end(fs.readFileSync(f)); return; }
    r.statusCode = 404; return r.end();
  }
  r.setHeader("Content-Type", m[1]); r.end(m[0]);
}).listen(0);
const exe = process.env.CHROME_PATH || ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "C:/Program Files/Google/Chrome/Application/chrome.exe", "/usr/bin/google-chrome", "/usr/bin/chromium"].find((p) => fs.existsSync(p));
const b = await puppeteer.launch({ executablePath: exe, headless: true, args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist", "--no-proxy-server"].concat(process.getuid && process.getuid() === 0 ? ["--no-sandbox"] : []) });
const pg = await b.newPage(); await pg.setViewport({ width: +W, height: +H });
pg.on("pageerror", (e) => console.error("page error:", e.message)); pg.on("console", (m) => m.type() === "error" && console.error("page:", m.text()));
await pg.goto(`http://127.0.0.1:${srv.address().port}/`); await pg.waitForFunction("window.ready === true", { timeout: 120000 });
const n = Math.round(+dur * +fps);
for (let f = 0; f < n; f++) {
  const url = await pg.evaluate((t) => window.frame(t), f / +fps);
  fs.writeFileSync(path.join(out, `f${String(f).padStart(5, "0")}.jpg`), Buffer.from(url.split(",")[1], "base64"));
  if (f % 30 === 0) console.log(`frame ${f}/${n}`);
}
await b.close(); srv.close();
