// Tabletop Miniature kit (three.js r187): toy-scale props, studio light, tilt-shift post pass, camera helpers.
// Units: 1 = 1 cm of tabletop. A tiny worker is ~2.2 tall. Everything is plastic/clay toy material.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

export const W = 1080, H = 1920;
export const rand = (seed) => { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };
export const ease = (u) => (u = Math.min(Math.max(u, 0), 1), u * u * (3 - 2 * u));
export const easeOut = (u) => (u = Math.min(Math.max(u, 0), 1), 1 - (1 - u) ** 3);
export const lerp = (a, b, u) => a + (b - a) * u;
export const v3 = (x, y, z) => new THREE.Vector3(x, y, z);

// ---------------------------------------------------------------- materials
const cache = {};
export function toy(color, rough = 0.45, extra = {}) {
  const k = color + '|' + rough + JSON.stringify(extra);
  if (!cache[k]) cache[k] = new THREE.MeshPhysicalMaterial({ color, roughness: rough, clearcoat: 0.35, clearcoatRoughness: 0.4, ...extra });
  return cache[k];
}
export function mesh(geo, mat, { cast = true, receive = true } = {}) {
  const m = new THREE.Mesh(geo, mat); m.castShadow = cast; m.receiveShadow = receive; return m;
}
function canvasTex(w, h, draw, repeat = 1) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(repeat, repeat); t.anisotropy = 4; return t;
}
export function woodTex(base = '#b88456', seed = 3) {
  const r = rand(seed);
  return canvasTex(1024, 1024, (g, w, h) => {
    g.fillStyle = base; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 260; i++) { const y = r() * h; g.strokeStyle = `rgba(${60 + r() * 40},${35 + r() * 25},${15},${0.05 + r() * 0.12})`; g.lineWidth = 1 + r() * 4; g.beginPath(); g.moveTo(0, y); for (let x = 0; x <= w; x += 32) g.lineTo(x, y + Math.sin(x * 0.01 + i) * 6); g.stroke(); }
  });
}

// ---------------------------------------------------------------- stage
export function stage(canvas, { bg = 0xf3e6d6, table = '#c08a5a', sun = [30, 60, 25], warm = 0xfff1dc } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(W, H, false); renderer.setPixelRatio(1);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05; renderer.outputColorSpace = THREE.SRGBColorSpace;
  const scene = new THREE.Scene(); scene.background = new THREE.Color(bg);
  const cam = new THREE.PerspectiveCamera(30, W / H, 0.5, 2000);
  const key = new THREE.DirectionalLight(warm, 3.2); key.position.set(...sun); key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, { left: -70, right: 70, top: 70, bottom: -70, near: 1, far: 300 }); key.shadow.bias = -0.0004; key.shadow.radius = 4;
  scene.add(key, new THREE.HemisphereLight(0xdfeaff, 0x7a5a3a, 1.1));
  if (table !== null) { const tbl = mesh(new THREE.PlaneGeometry(2400, 1200), new THREE.MeshStandardMaterial({ map: woodTex(table), roughness: 0.6 }), { cast: false });
  tbl.material.map.repeat.set(24, 12); tbl.rotation.x = -Math.PI / 2; tbl.position.x = 400; scene.add(tbl); }  // table: null = no desk (figure stories)
  scene.userData.renderer = renderer;  // for envLight()
  return { renderer, scene, cam, key };
}

// ---------------------------------------------------------------- tilt-shift post (two separable passes, blur by screen y)
export function tiltShift(renderer) {
  const rt = () => new THREE.WebGLRenderTarget(W, H, { samples: 4, type: THREE.HalfFloatType, colorSpace: THREE.LinearSRGBColorSpace });
  const a = rt(), b = rt();
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); const qs = new THREE.Scene(); qs.add(quad); const qc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const mat = (fin) => new THREE.ShaderMaterial({
    uniforms: { tex: { value: null }, dir: { value: new THREE.Vector2() }, focusY: { value: 0.5 }, band: { value: 0.1 }, amount: { value: 14 }, sat: { value: 1.25 }, vig: { value: 0.35 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }',
    fragmentShader: `uniform sampler2D tex; uniform vec2 dir; uniform float focusY, band, amount, sat, vig; varying vec2 vUv;
      void main(){
        float d = max(abs(vUv.y - focusY) - band, 0.0); float r = amount * smoothstep(0.0, 0.32, d);
        vec4 acc = vec4(0.); float wsum = 0.;
        for (int i = -8; i <= 8; i++) { float f = float(i) / 8.0; float w = exp(-f*f*2.5); acc += texture2D(tex, vUv + dir * f * r / vec2(${W}.,${H}.)) * w; wsum += w; }
        vec4 c = acc / wsum;
        ${fin ? `float l = dot(c.rgb, vec3(0.299,0.587,0.114)); c.rgb = mix(vec3(l), c.rgb, sat); c.rgb = (c.rgb - 0.5) * 1.06 + 0.5;
        float v = length((vUv - 0.5) * vec2(1.0, 0.75)); c.rgb *= 1.0 - vig * v * v * 1.6;` : ''}
        gl_FragColor = c;
        ${fin ? '#include <colorspace_fragment>' : ''}
      }`
  });
  const mh = mat(false), mv = mat(true);
  return {
    params: { focusY: 0.5, band: 0.1, amount: 14, sat: 1.25, vig: 0.35 },
    render(scene, cam) {
      const p = this.params;
      for (const m of [mh, mv]) Object.assign(m.uniforms.focusY, { value: p.focusY }), m.uniforms.band.value = p.band, m.uniforms.amount.value = p.amount, m.uniforms.sat.value = p.sat, m.uniforms.vig.value = p.vig;
      renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.setRenderTarget(a); renderer.render(scene, cam);
      const tm = renderer.toneMapping; renderer.toneMapping = THREE.NoToneMapping;
      mh.uniforms.tex.value = a.texture; mh.uniforms.dir.value.set(1, 0); quad.material = mh; renderer.setRenderTarget(b); renderer.render(qs, qc);
      mv.uniforms.tex.value = b.texture; mv.uniforms.dir.value.set(0, 1); quad.material = mv; renderer.setRenderTarget(null); renderer.render(qs, qc);
      renderer.toneMapping = tm;
    }
  };
}

// ---------------------------------------------------------------- props
const SKIN = [0xf1c7a1, 0xd99a6c, 0xa86b45, 0x6e4529];
export function worker(seed = 1, { shirt, hat = 0xffc21a } = {}) {
  const r = rand(seed), g = new THREE.Group();
  const sh = shirt ?? [0x2f6fde, 0xe5533d, 0x2fa36b, 0xf08a24, 0x7a52d1][Math.floor(r() * 5)];
  const legs = []; for (const x of [-0.22, 0.22]) { const l = mesh(new THREE.CapsuleGeometry(0.16, 0.6, 4, 8), toy(0x34405a)); l.position.set(x, 0.45, 0); g.add(l); legs.push(l); }
  const body = mesh(new THREE.CapsuleGeometry(0.36, 0.55, 4, 10), toy(sh)); body.position.y = 1.25; g.add(body);
  const head = mesh(new THREE.SphereGeometry(0.33, 16, 12), toy(SKIN[Math.floor(r() * 4)], 0.6)); head.position.y = 1.98; g.add(head);
  const helm = mesh(new THREE.SphereGeometry(0.36, 16, 8, 0, Math.PI * 2, 0, Math.PI / 2), toy(hat, 0.3)); helm.position.y = 2.04; g.add(helm);
  const brim = mesh(new THREE.CylinderGeometry(0.44, 0.44, 0.05, 16), toy(hat, 0.3)); brim.position.y = 2.05; g.add(brim);
  const arms = []; for (const x of [-0.46, 0.46]) { const a = mesh(new THREE.CapsuleGeometry(0.12, 0.5, 4, 8), toy(sh)); a.position.set(x, 1.3, 0); g.add(a); arms.push(a); }
  g.userData = { legs, arms, body, head, phase: r() * 6.28 };
  return g;
}
export function animWorker(w, t, { walk = 0, work = 0, cheer = 0 } = {}) {
  const u = w.userData, p = t * 9 + u.phase;
  u.legs[0].rotation.x = Math.sin(p) * 0.6 * walk; u.legs[1].rotation.x = -Math.sin(p) * 0.6 * walk;
  u.arms[0].rotation.x = -Math.sin(p) * 0.5 * walk + Math.sin(p * 0.8) * 0.9 * work - 2.6 * cheer; u.arms[1].rotation.x = Math.sin(p) * 0.5 * walk + Math.sin(p * 0.8 + 1) * 0.9 * work - 2.6 * cheer;
  w.position.y = Math.abs(Math.sin(p)) * 0.08 * walk + Math.abs(Math.sin(t * 7 + u.phase)) * 0.25 * cheer;
}
export function mound(color, r = 4, h = 2.5, seed = 1) {
  const geo = new THREE.SphereGeometry(r, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2); const pos = geo.attributes.position; const rr = rand(seed);
  for (let i = 0; i < pos.count; i++) { const y = pos.getY(i); pos.setY(i, y * h / r * (0.92 + rr() * 0.16)); }
  geo.computeVertexNormals(); return mesh(geo, toy(color, 0.95, { clearcoat: 0 }));
}
export function box(w, h, d, color, rough = 0.5) { const m = mesh(new THREE.BoxGeometry(w, h, d), toy(color, rough)); m.position.y = h / 2; return m; }
export function cyl(r, h, color, seg = 24, rough = 0.45) { const m = mesh(new THREE.CylinderGeometry(r, r, h, seg), toy(color, rough)); return m; }
export function building(w, h, d, color, roof = 0x8a3b2e) {
  const g = new THREE.Group(); g.add(box(w, h, d, color, 0.7));
  const rf = mesh(new THREE.ConeGeometry(Math.max(w, d) * 0.74, h * 0.45, 4), toy(roof, 0.6)); rf.rotation.y = Math.PI / 4; rf.position.y = h + h * 0.22; rf.scale.set(w / Math.max(w, d), 1, d / Math.max(w, d)); g.add(rf);
  for (let i = 0; i < Math.floor(w / 1.6); i++) { const win = box(0.7, 0.9, 0.05, 0x2b3a55, 0.2); win.position.set(-w / 2 + 1 + i * 1.6, h * 0.55, d / 2 + 0.03); g.add(win); }
  return g;
}
export function tree(seed = 1, s = 1) {
  const r = rand(seed), g = new THREE.Group(); const tr = cyl(0.25 * s, 2 * s, 0x7a5233); tr.position.y = s; g.add(tr);
  const c = mesh(new THREE.SphereGeometry(1.4 * s, 12, 10), toy([0x4caf50, 0x3f9b46, 0x6cbf4a][Math.floor(r() * 3)], 0.8)); c.position.y = 2.6 * s; c.scale.y = 1.15; g.add(c); return g;
}
export function kiln() {
  const g = new THREE.Group(); const b = box(8, 6, 6, 0xb5563c, 0.9); g.add(b);
  const door = box(3.2, 3, 0.1, 0xff8a2a, 0.3); door.position.set(0, 1.6, 3.05); door.material = new THREE.MeshStandardMaterial({ color: 0xff8a2a, emissive: 0xff6a10, emissiveIntensity: 2.2 }); g.add(door);
  const ch = cyl(0.8, 5, 0x8c3f2e); ch.position.set(2.5, 8, -1.5); g.add(ch);
  const glow = new THREE.PointLight(0xff7a20, 40, 20, 2); glow.position.set(0, 2, 4.5); g.add(glow); g.userData.door = door; return g;
}
export function smoke(n = 6, seed = 2) {
  const g = new THREE.Group(), r = rand(seed);
  for (let i = 0; i < n; i++) { const p = mesh(new THREE.SphereGeometry(0.7 + r(), 12, 10), new THREE.MeshStandardMaterial({ color: 0xf2f2f2, roughness: 1, transparent: true, opacity: 0.9 }), { cast: false }); p.userData.o = r(); g.add(p); }
  g.userData.tick = (t) => g.children.forEach((p, i) => { const u = (t * 0.25 + p.userData.o + i / n) % 1; p.position.set(Math.sin(i * 2 + t) * 0.8 * u, u * 9, 0); p.scale.setScalar(0.5 + u * 1.4); p.material.opacity = 0.9 * (1 - u); });
  return g;
}
export function conveyor(len = 20, w = 3) {
  const g = new THREE.Group(); const frame = box(len, 1.2, w + 0.4, 0x5c6470, 0.5); g.add(frame);
  const tex = canvasTex(256, 64, (c, W2, H2) => { c.fillStyle = '#2b2e33'; c.fillRect(0, 0, W2, H2); c.fillStyle = '#3d4249'; for (let x = 0; x < W2; x += 32) c.fillRect(x, 0, 14, H2); });
  tex.repeat.set(len / 2, 1); const belt = mesh(new THREE.PlaneGeometry(len, w), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.8 }), { cast: false });
  belt.rotation.x = -Math.PI / 2; belt.position.y = 1.22; g.add(belt);
  for (let i = 0; i < 4; i++) { const leg = box(0.4, 1.2, 0.4, 0x3a3f47); leg.position.set(-len / 2 + 1 + i * (len - 2) / 3, 0, w / 2); g.add(leg); }
  g.userData.tick = (t, speed = 1) => { tex.offset.x = -t * speed * 0.5; }; return g;
}
export function slat(len = 12, w = 4, h = 0.5, grooves = 8, color = 0xd9a066) {
  // a cedar slat with semicircular grooves along its length (grooves drawn as dark stripes + shallow channels)
  const g = new THREE.Group(); const b = mesh(new THREE.BoxGeometry(len, h, w), new THREE.MeshStandardMaterial({ map: woodTex('#d9a066', 7), roughness: 0.7 })); b.position.y = h / 2; g.add(b);
  for (let i = 0; i < grooves; i++) { const z = -w / 2 + (i + 0.5) * w / grooves; const gr = mesh(new THREE.CylinderGeometry(0.17, 0.17, len, 12, 1, false, 0, Math.PI), toy(0x9c6a3c, 0.9), { cast: false }); gr.rotation.z = Math.PI / 2; gr.rotation.x = Math.PI; gr.position.set(0, h + 0.001, z); g.add(gr); }
  return g;
}
export function pencil(len = 30, r = 1, color = 0xf5c400, { eraser = true } = {}) {
  // hexagonal body, cedar cone, graphite tip, silver ferrule, pink eraser. Lies along +x.
  const g = new THREE.Group(); const body = mesh(new THREE.CylinderGeometry(r, r, len, 6), toy(color, 0.35)); body.rotation.z = Math.PI / 2; g.add(body);
  const cone = mesh(new THREE.ConeGeometry(r * 0.98, r * 3.2, 6), new THREE.MeshStandardMaterial({ color: 0xe2b07a, roughness: 0.8 })); cone.rotation.z = -Math.PI / 2; cone.position.x = len / 2 + r * 1.6; g.add(cone);
  const tip = mesh(new THREE.ConeGeometry(r * 0.32, r * 1.0, 12), toy(0x2a2a2e, 0.3)); tip.rotation.z = -Math.PI / 2; tip.position.x = len / 2 + r * 2.7; g.add(tip);
  if (eraser) {
    const fe = mesh(new THREE.CylinderGeometry(r * 1.02, r * 1.02, r * 1.6, 20), toy(0xc9ccd2, 0.25, { metalness: 0.9 })); fe.rotation.z = Math.PI / 2; fe.position.x = -len / 2 - r * 0.8; g.add(fe);
    const er = mesh(new THREE.CylinderGeometry(r * 0.96, r * 0.96, r * 1.6, 20), toy(0xf29aa8, 0.8)); er.rotation.z = Math.PI / 2; er.position.x = -len / 2 - r * 2.4; g.add(er);
  }
  g.userData.body = body; return g;
}
export function hand(skin = 0xf0c09a) {
  // stylised giant hand: rounded palm + four fingers + thumb; curls with userData.curl(u)
  const g = new THREE.Group(), m = toy(skin, 0.7, { clearcoat: 0.1 });
  const palm = mesh(new THREE.BoxGeometry(9, 2.6, 9), m); g.add(palm);
  const fingers = [];
  for (let i = 0; i < 4; i++) { const f = new THREE.Group(); const s = mesh(new THREE.CapsuleGeometry(1.0, 6 - Math.abs(i - 1.5) * 0.8, 6, 12), m); s.rotation.z = Math.PI / 2; s.position.x = 3.4; f.add(s); f.position.set(4.2, 0, -3.3 + i * 2.2); g.add(f); fingers.push(f); }
  const th = new THREE.Group(); const ts = mesh(new THREE.CapsuleGeometry(1.1, 4, 6, 12), m); ts.rotation.z = Math.PI / 2; ts.position.x = 2.6; th.add(ts); th.position.set(1.5, 0, 4.4); th.rotation.y = -0.7; g.add(th);
  g.userData.curl = (u) => { fingers.forEach((f) => (f.rotation.z = -1.3 * u)); th.rotation.z = -0.6 * u; };
  return g;
}

// ---------------------------------------------------------------- camera + subjects
export function orbit(t, dist, elev, azim) { const e = elev * Math.PI / 180, a = azim * Math.PI / 180; return new THREE.Vector3(t[0] + dist * Math.cos(e) * Math.sin(a), t[1] + dist * Math.sin(e), t[2] + dist * Math.cos(e) * Math.cos(a)); }
export function aim(cam, pos, look, fov = 38) { cam.position.copy(pos); cam.fov = fov; cam.updateProjectionMatrix(); cam.lookAt(look); }
export function screenBox(obj, cam) {
  // 2D box (px) of an object's bounds on screen, for keeping captions off it
  const b = new THREE.Box3().setFromObject(obj); if (b.isEmpty()) return null;
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) {
    const p = new THREE.Vector3(x, y, z).project(cam); if (p.z > 1) continue;
    const sx = (p.x + 1) / 2 * W, sy = (1 - p.y) / 2 * H; x0 = Math.min(x0, sx); y0 = Math.min(y0, sy); x1 = Math.max(x1, sx); y1 = Math.max(y1, sy);
  }
  if (x1 < 0 || y1 < 0 || x0 > W || y0 > H) return null;
  return [Math.max(0, x0), Math.max(0, y0), Math.min(W, x1), Math.min(H, y1)];
}
export function focusY(target, cam) { const p = target.clone().project(cam); return (p.y + 1) / 2; } // uv.y of a world point

// ---------------------------------------------------------------- Sculta models (models/<name>.sculta -> assets/models/<name>.glb)
// const prop = await K.glb('assets/models/mug.glb', { height: 3 }); prop.position.set(x, 0, z); scene.add(prop);
// Paths are relative to the project folder. Part names from the .sculta file are kept: prop.getObjectByName('handle').
// The model's lowest point sits at y = 0 and it is centred on x/z. Without an environment map metal reads almost black,
// so metalness is capped at maxMetal (default 0.3); call K.envLight(scene) once to light real metal and keep it.
const _glb = new Map();
export async function glb(url, { height, shadows = true, maxMetal = 0.3 } = {}) {
  if (!_glb.has(url)) _glb.set(url, new GLTFLoader().loadAsync('/' + url.replace(/^\/+/, '')));
  const src = (await _glb.get(url)).scene.clone(true), g = new THREE.Group(); g.add(src);
  src.traverse((m) => { if (!m.isMesh) return; m.castShadow = m.receiveShadow = shadows;
    if (maxMetal != null && m.material && m.material.metalness > maxMetal) { m.material = m.material.clone(); m.material.metalness = maxMetal; } });
  let b = new THREE.Box3().setFromObject(src); const h = b.max.y - b.min.y;
  if (height && h > 0) { src.scale.setScalar(height / h); b = new THREE.Box3().setFromObject(src); }
  const c = b.getCenter(new THREE.Vector3()); src.position.sub(new THREE.Vector3(c.x, b.min.y, c.z));
  return g;
}
/** Soft studio reflections (RoomEnvironment) for metal and glossy parts; k = strength. */
export function envLight(scene, k = 0.4) {
  const pm = new THREE.PMREMGenerator(scene.userData.renderer); scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = k; return scene.environment;
}
