// Render a figure story's frames with three.js in headless Chrome, several pages in parallel.
//   node render.mjs STORY.js PROJECT_DIR [--fps 30] [--pages 2] [--times 1,5.2] [--every 15] [--from s --to s] [--out frames]
// PROJECT_DIR must contain audio/lines.json (audio/talk.json optional). Writes PROJECT_DIR/frames/f00001.jpg ... and
// frames/subjects.json (per frame: subject boxes, the sharp tilt-shift band, speech-bubble anchors) for compose.py.
// Every file in PROJECT_DIR is served at /<path>, so a story loads Sculta models with K.glb('assets/models/<name>.glb')
// (built by engines/sculta/build.py PROJECT_DIR). three/addons/* map to three/examples/jsm.
// three + puppeteer(-core): $SHORTVOICE_NODE, else ~/.shortvoice/node/node_modules (setup.sh), else the repo's node_modules.
// Browser: $CHROME_PATH, an installed Chrome/Chromium, else the cached chrome-headless-shell (hyperframes / puppeteer).
import http from 'http'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
import os from 'os'; import { createRequire } from 'module';
const NM = [process.env.SHORTVOICE_NODE, path.join(os.homedir(), '.shortvoice', 'node', 'node_modules'), path.resolve(HERE, '..', '..', '..', 'node_modules')]
  .find((d) => d && fs.existsSync(path.join(d, 'three', 'build', 'three.module.js')));
if (!NM) { console.error('three.js not found: run setup.sh (installs three + puppeteer-core in ~/.shortvoice/node)'); process.exit(1); }
const req = createRequire(path.join(NM, 'x.js')); let puppeteer; try { puppeteer = req('puppeteer'); } catch { puppeteer = req('puppeteer-core'); }
const argv = process.argv.slice(2); const opt = (k, d) => { const i = argv.indexOf('--' + k); return i >= 0 ? argv[i + 1] : d; };
const story = path.resolve(argv[0]), proj = path.resolve(argv[1]); const fps = +opt('fps', 30), pages = +opt('pages', 2);
const meta = JSON.parse(fs.readFileSync(path.join(proj, 'audio/lines.json'))); const T = meta.duration;
const out = path.join(proj, opt('out', 'frames')); fs.mkdirSync(out, { recursive: true });
let frames;
if (opt('times')) frames = opt('times').split(',').map((s) => Math.round(+s * fps));
else { const f0 = Math.round(+opt('from', 0) * fps), f1 = Math.round(+opt('to', T) * fps), ev = +opt('every', 1); frames = []; for (let f = f0; f < f1; f += ev) frames.push(f); }
const types = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.html': 'text/html', '.json': 'application/json', '.glb': 'model/gltf-binary', '.gltf': 'model/gltf+json', '.bin': 'application/octet-stream', '.png': 'image/png', '.jpg': 'image/jpeg' };
const srv = http.createServer((q, s) => {
  const u = decodeURIComponent(q.url.split('?')[0]);
  const f = u.startsWith('/node_modules/') ? path.join(NM, u.slice(14)) : u.startsWith('/fig/') ? path.join(HERE, 'fig', u.slice(5)) : u.startsWith('/mini/') ? path.join(HERE, 'mini', u.slice(6)) : u === '/story.js' ? story : path.join(proj, u);
  fs.readFile(f, (e, d) => { if (e) { s.writeHead(404); s.end(); return; } s.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); s.end(d); });
});
await new Promise((r) => srv.listen(0, r)); const port = srv.address().port;
function cachedShell() {  // the headless Chrome that hyperframes / puppeteer downloaded, newest first
  const out = [];
  for (const base of [path.join(os.homedir(), '.cache', 'hyperframes', 'chrome', 'chrome-headless-shell'), path.join(os.homedir(), '.cache', 'puppeteer', 'chrome-headless-shell')]) {
    let vs = []; try { vs = fs.readdirSync(base); } catch { continue; }
    for (const v of vs) for (const d of (() => { try { return fs.readdirSync(path.join(base, v)); } catch { return []; } })())
      for (const n of ['chrome-headless-shell', 'chrome-headless-shell.exe']) { const p = path.join(base, v, d, n); if (fs.existsSync(p)) out.push([v.split('-').pop(), p]); }
  }
  const num = (v) => v.split('.').map((x) => x.padStart(6, '0')).join('.');
  return out.sort((a, b) => num(b[0]).localeCompare(num(a[0]))).map((x) => x[1]);
}
const exe = process.env.CHROME_PATH || ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', 'C:/Program Files/Google/Chrome/Application/chrome.exe', '/usr/bin/google-chrome', '/usr/bin/chromium', ...cachedShell()].find((p) => fs.existsSync(p));
if (!exe) { console.error('no Chrome found: set CHROME_PATH, or run `npx hyperframes doctor` once to download its headless Chrome'); process.exit(1); }
const browser = await puppeteer.launch({ executablePath: exe, headless: true, args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--mute-audio'] });
const subjects = {}; const t0 = Date.now(); let done = 0;
async function run(list) {
  const p = await browser.newPage(); await p.setViewport({ width: 1080, height: 1920 });
  p.on('pageerror', (e) => console.error('page error:', e.message)); p.on('console', (m) => m.type() === 'error' && console.error('console:', m.text()));
  await p.goto(`http://localhost:${port}/fig/page.html`); await p.waitForFunction('window.ready === true', { timeout: 120000 });
  for (const f of list) {
    const r = await p.evaluate((t) => window.renderAt(t), f / fps);
    fs.writeFileSync(path.join(out, `f${String(f).padStart(5, '0')}.jpg`), Buffer.from(r.img.split(',')[1], 'base64'));
    subjects[f] = { subjects: r.subjects, band: r.band, anchors: r.anchors, shot: r.shot };
    if (++done % 60 === 0) console.log(`${done}/${frames.length} frames, ${((Date.now() - t0) / done).toFixed(0)} ms/frame`);
  }
  await p.close();
}
const parts = Array.from({ length: pages }, (_, k) => frames.filter((_, i) => i % pages === k));
await Promise.all(parts.map(run));
const sf = path.join(out, 'subjects.json'); const prev = fs.existsSync(sf) ? JSON.parse(fs.readFileSync(sf)) : {};
fs.writeFileSync(sf, JSON.stringify({ ...prev, ...subjects, fps }));
console.log(`rendered ${frames.length} frames in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
await browser.close(); srv.close();
