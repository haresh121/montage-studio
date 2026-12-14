// Render a figure story's frames (three.js fallback) with headless Chrome (three.js page), several pages in parallel.
//   node render.mjs STORY.js PROJECT_DIR [--fps 30] [--pages 2] [--times 1,5.2] [--every 15] [--from s --to s]
// PROJECT_DIR must contain audio/lines.json. Writes PROJECT_DIR/frames/f00001.jpg ... and frames/subjects.json
// (per frame: subject boxes + the sharp tilt-shift band) for compose.py. CHROME_PATH picks the browser binary.
import http from 'http'; import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
import os from 'os'; import { createRequire } from 'module';
const NM = process.env.SHORTVOICE_NODE || path.join(os.homedir(), '.shortvoice', 'node', 'node_modules');  // setup.sh installs three + puppeteer here
const req = createRequire(path.join(NM, 'x.js')); let puppeteer; try { puppeteer = req('puppeteer'); } catch { puppeteer = req('puppeteer-core'); }
const argv = process.argv.slice(2); const opt = (k, d) => { const i = argv.indexOf('--' + k); return i >= 0 ? argv[i + 1] : d; };
const story = path.resolve(argv[0]), proj = path.resolve(argv[1]); const fps = +opt('fps', 30), pages = +opt('pages', 2);
const meta = JSON.parse(fs.readFileSync(path.join(proj, 'audio/lines.json'))); const T = meta.duration;
const out = path.join(proj, opt('out', 'frames')); fs.mkdirSync(out, { recursive: true });
let frames;
if (opt('times')) frames = opt('times').split(',').map((s) => Math.round(+s * fps));
else { const f0 = Math.round(+opt('from', 0) * fps), f1 = Math.round(+opt('to', T) * fps), ev = +opt('every', 1); frames = []; for (let f = f0; f < f1; f += ev) frames.push(f); }
const types = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.html': 'text/html', '.json': 'application/json' };
const srv = http.createServer((q, s) => {
  const u = decodeURIComponent(q.url.split('?')[0]);
  const f = u.startsWith('/node_modules/') ? path.join(NM, u.slice(14)) : u.startsWith('/fig/') ? path.join(HERE, 'fig', u.slice(5)) : u.startsWith('/mini/') ? path.join(HERE, 'mini', u.slice(6)) : u === '/story.js' ? story : path.join(proj, u);
  fs.readFile(f, (e, d) => { if (e) { s.writeHead(404); s.end(); return; } s.writeHead(200, { 'Content-Type': types[path.extname(f)] || 'application/octet-stream' }); s.end(d); });
});
await new Promise((r) => srv.listen(0, r)); const port = srv.address().port;
const exe = process.env.CHROME_PATH || ['/usr/bin/google-chrome', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/chromium'].find((p) => fs.existsSync(p));
const browser = await puppeteer.launch({ executablePath: exe, headless: 'new', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--no-sandbox', '--mute-audio'] });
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
