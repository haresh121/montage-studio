// Figure kit (three.js): chibi/stick figurines with joints, poses, blinking faces and talking mouths, plus the sets
// (shelf, books, night window, lamp, room, clock, cat paw). Units: a chibi figure is ~6 tall; three.js axes, Y up, +z = toward the viewer.
import * as THREE from 'three';
import * as K from '/mini/kit.js';
const D = Math.PI / 180;
const MAT = {
  glossy: (c) => new THREE.MeshPhysicalMaterial({ color: c, roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.08 }),
  wood: (c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.6, map: K.woodTex('#' + c.toString(16).padStart(6, '0'), 5) }),
  flat: (c) => new THREE.MeshBasicMaterial({ color: c }),
  clay: (c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.85 }),
  vinyl: (c) => new THREE.MeshPhysicalMaterial({ color: c, roughness: 0.42, clearcoat: 0.25 }),
  felt: (c) => new THREE.MeshPhysicalMaterial({ color: c, roughness: 1, sheen: 1, sheenRoughness: 0.4, sheenColor: new THREE.Color(c).multiplyScalar(1.3) }),
  porcelain: (c) => new THREE.MeshPhysicalMaterial({ color: c, roughness: 0.08, clearcoat: 1, clearcoatRoughness: 0.02 }),
};
export const COLORS = {
  glossy: { body: 0xf4f4f2, head: 0xf7f7f5 }, wood: { body: 0xd9b27c, head: 0xdcb683 }, flat: { body: 0x141418, head: 0xffffff },
  clay: { body: 0x5a8bd6, head: 0xf0c49a }, vinyl: { body: 0x7cc6c0, head: 0xf6d8bd, hair: 0x3b2a2a, shoe: 0xf26d5b },
  felt: { body: 0xd98b6a, head: 0xe8b48f, hair: 0x6b4a3a, shoe: 0x5a6b8c }, porcelain: { body: 0xf6f4ef, head: 0xfbf8f2, paint: 0x2d55a8 },
};
const PROP = { stick: { leg: [2.3, 2.2], arm: [1.75, 1.6], torso: 3.1, neck: 0.35, head: 0.95, hipw: 0.42, shw: 0.7, r: 0.2, foot: 0.32 },
               chibi: { leg: [0.75, 0.7], arm: [0.85, 0.75], torso: 1.75, neck: 0.1, head: 1.55, hipw: 0.38, shw: 0.62, r: 0.3, foot: 0.36 } };
const seg = (r0, r1, len, m) => { const s = K.mesh(new THREE.CylinderGeometry(r1, r0, len, 16), m); s.position.y = -len / 2; return s; };
const ball = (r, m) => K.mesh(new THREE.SphereGeometry(r, 18, 12), m);
// Figure faces +z (the viewer). Pose angles: x swing (forward -), y sideways (left out -), z twist.
export function figure(look = 'glossy', body, colors = {}, { accessory = null, face = null, seed = 0 } = {}) {
  body = body || (['vinyl', 'felt', 'porcelain'].includes(look) ? 'chibi' : 'stick');
  const P = PROP[body], C = { ...(COLORS[look] || COLORS.glossy), ...colors }, mk = MAT[look] || MAT.glossy;
  const mb = mk(C.body), mh = mk(C.head), r = P.r * (look === 'flat' ? 0.45 : 1) * (look === 'clay' ? 1.25 : 1);
  const root = new THREE.Group(), J = { root };
  const j = (name, parent, x, y, z) => { const g = new THREE.Group(); g.position.set(x, y, z); parent.add(g); J[name] = g; return g; };
  const hips = j('hips', root, 0, P.leg[0] + P.leg[1] + P.foot * 0.5, 0), spine = j('spine', hips, 0, 0, 0);
  if (body === 'stick') { const t = seg(r * 1.05, r * 1.05, P.torso, mb); t.position.y = P.torso / 2; spine.add(t); }
  else { const t = ball(1, mb); t.scale.set(P.shw * 1.25, P.torso / 2, P.shw); t.position.y = P.torso / 2; spine.add(t); }
  const neck = j('neck', spine, 0, P.torso + P.neck, 0), head = j('head', neck, 0, 0, 0), hr = P.head;
  const hm = ball(hr, look === 'flat' ? new THREE.MeshBasicMaterial({ color: 0xffffff }) : mh); hm.position.y = hr; head.add(hm);
  if (look === 'flat') { const ring = new THREE.Mesh(new THREE.TorusGeometry(hr, 0.08, 8, 40), mb); ring.position.y = hr; head.add(ring); J.billboard = ring; }
  if (face ?? (body === 'chibi' || ['flat', 'clay'].includes(look))) {
    const em = new THREE.MeshBasicMaterial({ color: 0x16161c }); J.eyes = [];
    for (const sx of [-1, 1]) { const e = ball(hr * (body === 'chibi' ? 0.16 : 0.1), em); e.scale.set(0.85, 1.15, 0.45); e.position.set(sx * hr * 0.34, hr * 1.08, hr * 0.92); head.add(e); J.eyes.push(e); }
    const m = ball(hr * 0.13, new THREE.MeshBasicMaterial({ color: 0x3a1d1d })); m.position.set(0, hr * 0.6, hr * 0.92); m.scale.set(1.4, 0.25, 0.4); head.add(m); J.mouth = m;
  }
  if (accessory === 'hair' || accessory === 'cap') { const h = K.mesh(new THREE.SphereGeometry(hr * 1.05, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2), mk(accessory === 'hair' ? (C.hair ?? 0x3b2a2a) : (C.shoe ?? 0xf26d5b))); h.position.y = hr * 1.15; head.add(h); }
  for (const [s, sx] of [['L', 1], ['R', -1]]) {
    const sh = j('shoulder_' + s, spine, sx * P.shw, P.torso * (body === 'stick' ? 0.92 : 0.78), 0); sh.add(seg(r, r * 0.92, P.arm[0], mb));
    const el = j('elbow_' + s, sh, 0, -P.arm[0], 0); el.add(seg(r * 0.92, r * 0.85, P.arm[1], mb)); const hd = ball(r * 1.3, body === 'chibi' ? mh : mb); hd.position.y = -P.arm[1]; el.add(hd);
    const th = j('thigh_' + s, hips, sx * P.hipw, 0, 0); th.add(seg(r * 1.08, r, P.leg[0], mb));
    const kn = j('knee_' + s, th, 0, -P.leg[0], 0); kn.add(seg(r, r * 0.9, P.leg[1], mb)); const ft = ball(1, mk(C.shoe ?? C.body)); ft.scale.set(P.foot * 0.9, P.foot * 0.6, P.foot * 1.6); ft.position.set(0, -P.leg[1] - P.foot * 0.2, P.foot * 0.6); kn.add(ft);
  }
  root.userData = { J, body, look, P, seed };
  return root;
}
export const POSES = {  // joint: [x, y, z] degrees: x swing (forward -), y sideways (left limbs out -), z twist
  stand: { shoulder_L: [0, -6, 0], shoulder_R: [0, 6, 0] },
  wave: { shoulder_L: [0, -6, 0], shoulder_R: [0, 150, 0], elbow_R: [0, -25, 0], head: [0, 0, 8] },
  point: { shoulder_R: [-85, 10, 0], shoulder_L: [0, -6, 0], head: [0, 0, -10] },
  think: { shoulder_R: [-40, 18, 0], elbow_R: [-130, 0, 0], shoulder_L: [-25, -10, 0], elbow_L: [-90, 0, 20], head: [8, 10, 0] },
  shrug: { shoulder_L: [-10, -45, 0], elbow_L: [-80, 0, -30], shoulder_R: [-10, 45, 0], elbow_R: [-80, 0, 30], head: [0, 8, 0] },
  cheer: { shoulder_L: [0, -160, 0], shoulder_R: [0, 160, 0], elbow_L: [0, 15, 0], elbow_R: [0, -15, 0], head: [-12, 0, 0] },
  sad: { spine: [14, 0, 0], neck: [18, 0, 0], shoulder_L: [5, -3, 0], shoulder_R: [5, 3, 0] },
  sit: { thigh_L: [-90, 0, 0], thigh_R: [-90, 0, 0], knee_L: [90, 0, 0], knee_R: [90, 0, 0], shoulder_L: [-20, -5, 0], shoulder_R: [-20, 5, 0], elbow_L: [-40, 0, 0], elbow_R: [-40, 0, 0] },
  talk: { shoulder_R: [-30, 12, 0], elbow_R: [-70, 0, 0], shoulder_L: [0, -8, 0] },
  hug: { shoulder_L: [-70, -10, 0], shoulder_R: [-70, 10, 0], elbow_L: [-60, 0, 40], elbow_R: [-60, 0, -40] },
  dance: { shoulder_L: [0, -120, 0], elbow_L: [0, 40, 0], shoulder_R: [-30, 40, 0], elbow_R: [-90, 0, 0], thigh_L: [-35, 0, 0], knee_L: [60, 0, 0], spine: [0, 8, 0], head: [0, -10, 0] },
  fall: { spine: [-10, 0, 0], shoulder_L: [0, -120, 0], shoulder_R: [0, 130, 0], thigh_L: [-40, 0, 0], thigh_R: [20, 0, 0], knee_R: [50, 0, 0] },
  run: { thigh_L: [-55, 0, 0], knee_L: [70, 0, 0], thigh_R: [35, 0, 0], knee_R: [95, 0, 0], shoulder_L: [50, 0, 0], elbow_L: [-80, 0, 0], shoulder_R: [-60, 0, 0], elbow_R: [-90, 0, 0], spine: [-12, 0, 0] },
};
const P0 = [0, 0, 0], named = (p) => (typeof p === 'string' ? POSES[p] : p);
export const walkpose = (t, sp = 1, a = 1) => { const ph = t * 7.5 * sp, s = Math.sin(ph); return { thigh_L: [-28 * s * a, 0, 0], thigh_R: [28 * s * a, 0, 0], knee_L: [Math.max(0, -45 * Math.sin(ph - 0.9)) * a, 0, 0], knee_R: [Math.max(0, 45 * Math.sin(ph - 0.9)) * a, 0, 0], shoulder_L: [22 * s * a, -6, 0], shoulder_R: [-22 * s * a, 6, 0], elbow_L: [-15 * a, 0, 0], elbow_R: [-15 * a, 0, 0], spine: [-3 * a, 0, 4 * s * a] }; };
// mixpose(a, b, u): blend two poses (names or objects) by u (0..1, eased). addpose(a, b): add joint angles.
export function mixpose(a, b, u) { a = named(a); b = named(b); u = K.ease(u); const o = {}; for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) { const x = a[k] || P0, y = b[k] || P0; o[k] = x.map((v, i) => v + (y[i] - v) * u); } return o; }
export function addpose(a, b) { a = named(a); b = named(b); const o = {}; for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) { const x = a[k] || P0, y = b[k] || P0; o[k] = x.map((v, i) => v + y[i]); } return o; }
// pose(fig, nameOrObject, t, idle=true): idle adds breathing + slight sway so figures are never frozen.
export function pose(fig, p, t = 0, idle = true) {
  p = named(p); const J = fig.userData.J;
  if (idle) { const b = Math.sin(t * 2.2 + (fig.userData.seed || 0)) * 2; p = addpose(p, { spine: [b * 0.6, 0, 0], neck: [-b * 0.4, 0, b * 0.8], shoulder_L: [0, -Math.abs(b) * 0.5, 0], shoulder_R: [0, Math.abs(b) * 0.5, 0] }); }
  for (const k of Object.keys(J)) { const g = J[k]; if (!g.isGroup || k === 'root' || k === 'hips') continue; let [x, y, z] = p[k] || P0; if (fig.userData.body === 'chibi' && k.startsWith('shoulder')) y = Math.max(-115, Math.min(115, y));  // big heads: keep raised arms clear
    g.rotation.set(x * D, z * D, -y * D); }  // x swing about X; twist about Y (up); sideways about -Z
}
// walk_bob(fig, t, speed, amp): hips bob while walking; call after pose().
export function walkBob(fig, t, sp = 1, a = 1) { const P = fig.userData.P; fig.userData.J.hips.position.y = P.leg[0] + P.leg[1] + P.foot * 0.5 + Math.abs(Math.sin(t * 7.5 * sp)) * 0.12 * a * (fig.userData.body === 'stick' ? 1 : 0.6); }
// place(fig, x, y, z, facingDeg): stand a figure; facing 0 = toward the viewer, 90 = toward +x.
export function place(fig, x, y, z, facing = 0) { fig.position.set(x, y, z); fig.rotation.set(0, facing * D, 0); }
// face(fig, t, talk 0..1, seed, mood 'neutral'|'happy'): blink every few seconds, open the mouth with the voice.
export function face(fig, t, talk = 0, seed = 0, mood = 'neutral') {
  const J = fig.userData.J; if (J.eyes) { const k = ((t + seed * 0.37) % 3.7) < 0.12 ? 0.12 : 1; J.eyes.forEach((e) => (e.scale.y = 1.15 * k)); }
  if (J.mouth) { const o = Math.min(1, Math.max(0, talk)), w = mood === 'happy' ? 1.8 : 1.4; J.mouth.scale.set(w * (1 - 0.25 * o), 0.25 + 1.1 * o, 0.4); }
}
export function billboard(fig, cam) { const J = fig.userData.J; if (J.billboard) J.billboard.parent.lookAt(cam.position.x, J.billboard.parent.getWorldPosition(new THREE.Vector3()).y, cam.position.z); }
export function headPoint(fig) { const J = fig.userData.J; return J.head.localToWorld(new THREE.Vector3(0, fig.userData.P.head * 2.25, 0)); }
export function cyc(scene, color = 0xece7df) { const m = new THREE.MeshStandardMaterial({ color, roughness: 0.9 }); const f = K.mesh(new THREE.PlaneGeometry(400, 400), m, { cast: false }); f.rotation.x = -Math.PI / 2; scene.add(f);
  const w = K.mesh(new THREE.CylinderGeometry(40, 40, 400, 24, 1, true, Math.PI, Math.PI / 2), m, { cast: false }); w.rotation.z = Math.PI / 2; w.material.side = THREE.DoubleSide; w.position.set(0, 40, -60); scene.add(w);
  const b = K.mesh(new THREE.PlaneGeometry(400, 160), m, { cast: false }); b.position.set(0, 120, -100); scene.add(b); }

// ---------------------------------------------------------------- sets (positions in scene units, y up)
const mat = (c, rough = 0.6, extra = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: rough, ...extra });
const boxm = (w, h, d, m) => K.mesh(new THREE.BoxGeometry(w, h, d), m);
export function room(scene, { wall = 0xe9dcc8, floor = 0x9c7650, w = 60, d = 40, h = 36 } = {}) {
  const g = new THREE.Group(); const fl = boxm(w, 1, d, new THREE.MeshStandardMaterial({ map: K.woodTex('#' + floor.toString(16).padStart(6, '0'), 4), roughness: 0.6 })); fl.position.set(0, -0.5, -d / 2 + 10); g.add(fl);
  for (const [x, z, ww, dd] of [[0, -d + 10, w, 1], [-w / 2, -d / 2 + 10, 1, d], [w / 2, -d / 2 + 10, 1, d]]) { const b = boxm(ww, h, dd, mat(wall, 0.9)); b.position.set(x, h / 2, z); g.add(b); }
  scene.add(g); return g;
}
// shelf(scene, {color, w, depth, y, back}): a long board seen from the front (figurines stand on it at y).
export function shelf(scene, { color = 0x8a5a3c, w = 70, depth = 10, y = 0, back = true } = {}) {
  const g = new THREE.Group(); const b = boxm(w, 1.2, depth, new THREE.MeshStandardMaterial({ map: K.woodTex('#' + color.toString(16).padStart(6, '0'), 6), roughness: 0.6 })); b.position.y = y - 0.6; g.add(b);
  if (back) { const bk = boxm(w, 60, 1, mat(0x3a3240, 0.9)); bk.position.set(0, y + 29, -depth / 2 - 0.5); g.add(bk); }
  scene.add(g); return g;
}
export function books(scene, x0, y, z, n = 8, seed = 3, h = [9, 13]) {
  const r = K.rand(seed), g = new THREE.Group(); let x = x0; const C = [0xb5483f, 0x2f5c8a, 0xd9a441, 0x3f7a5a, 0x7a4b8c, 0xe2ddd0];
  for (let i = 0; i < n; i++) { const bw = 1.2 + r() * 1, bh = h[0] + r() * (h[1] - h[0]); const b = boxm(bw, bh, 7, mat(C[Math.floor(r() * C.length)], 0.6)); b.position.set(x + bw / 2, y + bh / 2, z); g.add(b); x += bw + 0.08; }
  scene.add(g); return g;
}
// nightWindow(scene, x, y, z, w, h): window in the back wall with a night sky, moon and cool moonlight.
// For morning: g.userData.sky.material.color.set(0x9fd0ff), g.userData.moon.visible = false, g.userData.light.intensity = 0.
export function nightWindow(scene, x, y, z, w = 26, h = 34, moon = true) {
  const g = new THREE.Group(); const sky = boxm(w, h, 0.2, new THREE.MeshBasicMaterial({ color: 0x2a3f7a })); sky.position.y = h / 2; g.add(sky); g.userData.sky = sky;
  if (moon) { const mo = K.mesh(new THREE.SphereGeometry(2.6, 20, 12), new THREE.MeshBasicMaterial({ color: 0xfff3c4 })); mo.position.set(w * 0.25, h * 0.75, 0.3); g.add(mo); g.userData.moon = mo; }
  for (const [bx, by, bw, bh] of [[0, -0.8, w + 3, 1.6], [0, h + 0.8, w + 3, 1.6], [-w / 2 - 0.8, h / 2, 1.6, h + 3], [w / 2 + 0.8, h / 2, 1.6, h + 3], [0, h / 2, 0.9, h], [0, h / 2, w, 0.9]]) { const f = boxm(bw, bh, 1.2, mat(0xece6dc, 0.6)); f.position.set(bx, by, 0.4); g.add(f); }
  const li = new THREE.SpotLight(0xa9c4ff, 900, 0, 0.9, 0.8, 2); li.position.set(0, h / 2, 6); li.target.position.set(0, -10, 40); g.add(li, li.target); g.userData.light = li;
  g.position.set(x, y, z); scene.add(g); return g;
}
// lamp(scene, x, y, z, {color, power}): small desk lamp with a warm point light (power ~ intensity in three.js units).
export function lamp(scene, x, y, z, { color = 0xffd9a0, power = 600 } = {}) {
  const g = new THREE.Group(), dark = mat(0x30343c, 0.4);
  const base = K.mesh(new THREE.CylinderGeometry(2.2, 2.2, 0.6, 24), dark); base.position.y = 0.3; g.add(base);
  const pole = K.mesh(new THREE.CylinderGeometry(0.25, 0.25, 9, 12), dark); pole.position.y = 5; g.add(pole);
  const shade = K.mesh(new THREE.CylinderGeometry(1.8, 3.2, 3.5, 28, 1, true), mat(0xf2e6cf, 0.8, { emissive: color, emissiveIntensity: 1.2, side: THREE.DoubleSide }), { cast: false }); shade.position.y = 10.5; g.add(shade);
  const li = new THREE.PointLight(color, power, 0, 2); li.position.y = 9.5; li.castShadow = true; li.shadow.mapSize.set(1024, 1024); li.shadow.bias = -0.002; g.add(li); g.userData.light = li;
  g.position.set(x, y, z); scene.add(g); return g;
}
// clock(scene, x, y, z, r): wall/desk clock; setClock(g, turns) moves the hand.
export function clock(scene, x, y, z, r = 3, color = 0xf4f1ea) {
  const g = new THREE.Group(); const f = K.mesh(new THREE.CylinderGeometry(r, r, 0.6, 40), mat(color, 0.4)); f.rotation.x = Math.PI / 2; g.add(f);
  const rim = K.mesh(new THREE.CylinderGeometry(r * 1.08, r * 1.08, 0.5, 40), mat(0xe25b45, 0.3)); rim.rotation.x = Math.PI / 2; rim.position.z = -0.1; g.add(rim);
  const hp = new THREE.Group(); hp.position.z = 0.4; const hd = boxm(0.25, r * 0.8, 0.12, mat(0x222222, 0.3)); hd.position.y = r * 0.4; hp.add(hd); g.add(hp); g.userData.hand = hp;
  g.position.set(x, y, z); scene.add(g); return g;
}
export function setClock(g, turns) { g.userData.hand.rotation.z = -turns * 2 * Math.PI; }
// paw(scene, {color, pad, s}): a giant felt cat paw, toes toward +z; turn it with rotation.y.
export function paw(scene, { color = 0x8a8f99, pad = 0xf2b8c0, s = 1 } = {}) {
  const g = new THREE.Group(), m = MAT.felt(color), pm = MAT.felt(pad);
  const b = ball(1, m); b.scale.set(9 * s, 5 * s, 7 * s); g.add(b);
  for (const dx of [-5, -1.7, 1.7, 5]) { const t = ball(2.3 * s, m); t.position.set(dx * s, -1 * s, 6.2 * s); t.scale.set(1, 0.85, 1.1); g.add(t);
    const p = ball(0.9 * s, pm); p.position.set(0, -1.9, 0.3); p.scale.set(1, 0.4, 1); t.add(p); }
  scene.add(g); return g;
}
