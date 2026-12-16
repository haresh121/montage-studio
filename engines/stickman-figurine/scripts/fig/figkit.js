// Figure kit (three.js r187): jointed stick figures / chibi figurines in 7 looks, posed by joint angles, plus sets.
// Bodies: 'stick' (~10 units tall) | 'chibi' (~6 units). Looks: glossy wood flat clay (stickman), vinyl felt porcelain (figurine).
// Joints (Groups, posed in DEGREES with pose()): root hips spine neck head shoulder_L/R elbow_L/R thigh_L/R knee_L/R.
// Figures face +z (the viewer). Units: y up, the floor is y = 0.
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
// Pose axes: x swing (forward -), y sideways (left limbs out -), z twist; knees bend +x, elbows -x. Figure faces +z (the viewer).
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
export const POSES = {  // joint: [x, y, z] degrees - x swing (forward -), y sideways (left limbs out -), z twist; unlisted joints go to 0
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
const asPose = (p) => (typeof p === 'string' ? POSES[p] : p) || {};
/** Blend two poses (names or dicts) by u (0..1, eased). */
export function mixpose(a, b, u) {
  a = asPose(a); b = asPose(b); u = K.ease(u); const o = {};
  for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) { const p = a[k] || [0, 0, 0], q = b[k] || [0, 0, 0]; o[k] = p.map((v, i) => v + (q[i] - v) * u); }
  return o;
}
/** Add two poses joint by joint (e.g. a walk cycle on top of an arm pose). */
export function addpose(a, b) {
  a = asPose(a); b = asPose(b); const o = {};
  for (const k of new Set([...Object.keys(a), ...Object.keys(b)])) { const p = a[k] || [0, 0, 0], q = b[k] || [0, 0, 0]; o[k] = p.map((v, i) => v + q[i]); }
  return o;
}
export const walkpose = (t, sp = 1, a = 1) => { const p = t * 7.5 * sp, s = Math.sin(p);
  return { thigh_L: [-28 * s * a, 0, 0], thigh_R: [28 * s * a, 0, 0], knee_L: [Math.max(0, -45 * Math.sin(p - 0.9)) * a, 0, 0], knee_R: [Math.max(0, 45 * Math.sin(p - 0.9)) * a, 0, 0],
    shoulder_L: [22 * s * a, -6, 0], shoulder_R: [-22 * s * a, 6, 0], elbow_L: [-15 * a, 0, 0], elbow_R: [-15 * a, 0, 0], spine: [-3 * a, 0, 4 * s * a] }; };
/** Apply a pose (name or dict). idle adds breathing + a slight sway so figures are never frozen. */
export function pose(fig, p, t = 0, idle = true) {
  p = asPose(p); const J = fig.userData.J;
  if (idle) { const b = Math.sin(t * 2.2 + (fig.userData.seed || 0)) * 2; p = addpose(p, { spine: [b * 0.6, 0, 0], neck: [-b * 0.4, 0, b * 0.8], shoulder_L: [0, -Math.abs(b) * 0.5, 0], shoulder_R: [0, Math.abs(b) * 0.5, 0] }); }
  for (const k of Object.keys(J)) { const g = J[k]; if (!g.isGroup || k === 'root' || k === 'hips') continue; let [x, y, z] = p[k] || [0, 0, 0]; if (fig.userData.body === 'chibi' && k.startsWith('shoulder')) y = Math.max(-115, Math.min(115, y));  // big heads: keep raised arms clear
    // pose x = swing (about three X); y = sideways (about three -Z); z = twist (about three Y)
    g.rotation.set(x * D, z * D, -y * D); }
}
/** Stand a figure at (x, y, z) (y up); facing 0 = toward the viewer (+z), 90 = toward +x. */
export function place(fig, x, y, z, facing = 0) { fig.position.set(x, y, z); fig.rotation.set(0, facing * D, 0); }
/** Root height that seats the figure's hips on a surface at height top (use with the 'sit' pose). */
export function sitY(fig, top) { const P = fig.userData.P; return top - (P.leg[0] + P.leg[1] + P.foot * 0.5) + P.r * 1.2; }
/** Hips bob for walking; call after pose(). */
export function walkBob(fig, t, speed = 1, amp = 1) { const { J, P, body } = fig.userData; J.hips.position.y = P.leg[0] + P.leg[1] + P.foot * 0.5 + Math.abs(Math.sin(t * 7.5 * speed)) * 0.12 * amp * (body === 'stick' ? 1 : 0.6); }
export function face(fig, t, talk = 0, seed = 0) {
  const J = fig.userData.J; if (J.eyes) { const k = ((t + seed * 0.37) % 3.7) < 0.12 ? 0.12 : 1; J.eyes.forEach((e) => (e.scale.y = 1.15 * k)); }
  if (J.mouth) J.mouth.scale.y = 0.25 + 1.1 * Math.min(1, Math.max(0, talk));
}
export function billboard(fig, cam) { const J = fig.userData.J; if (J.billboard) J.billboard.parent.lookAt(cam.position.x, J.billboard.parent.getWorldPosition(new THREE.Vector3()).y, cam.position.z); }
export function headPoint(fig) { const J = fig.userData.J; return J.head.localToWorld(new THREE.Vector3(0, fig.userData.P.head * 2.25, 0)); }
export function cyc(scene, color = 0xece7df) { const m = new THREE.MeshStandardMaterial({ color, roughness: 0.9 }); const f = K.mesh(new THREE.PlaneGeometry(400, 400), m, { cast: false }); f.rotation.x = -Math.PI / 2; scene.add(f);
  const w = K.mesh(new THREE.CylinderGeometry(40, 40, 400, 24, 1, true, Math.PI, Math.PI / 2), m, { cast: false }); w.rotation.z = Math.PI / 2; w.material.side = THREE.DoubleSide; w.position.set(0, 40, -60); scene.add(w);
  const b = K.mesh(new THREE.PlaneGeometry(400, 160), m, { cast: false }); b.position.set(0, 120, -100); scene.add(b); }

// ---------------------------------------------------------------- props + sets (y up, things stand on the floor at y = 0)
const grp = (...kids) => { const g = new THREE.Group(); kids.forEach((k) => g.add(k)); return g; };
/** A box whose origin is its bottom centre (scale grows it upward; place it with .position.set(x, 0, z)). */
export function block(w, h, d, color, rough = 0.5) { return grp(K.box(w, h, d, color, rough)); }
/** Three-wall room (back + left + right) with a wooden floor, open toward the camera (+z). */
export function room(scene, { wall = 0xe9dcc8, floor = 0x9c7650, w = 60, d = 40, h = 36 } = {}) {
  const g = new THREE.Group(); const fl = K.mesh(new THREE.BoxGeometry(w, 1, d), new THREE.MeshStandardMaterial({ map: K.woodTex('#' + floor.toString(16).padStart(6, '0'), 4), roughness: 0.6 }), { cast: false });
  fl.position.set(0, -0.5, -d / 2 + 10); g.add(fl);
  for (const [x, z, ww, dd] of [[0, -d + 10, w, 1], [-w / 2, -d / 2 + 10, 1, d], [w / 2, -d / 2 + 10, 1, d]]) { const b = K.box(ww, h, dd, wall, 0.9); b.position.x = x; b.position.z = z; g.add(b); }
  scene && scene.add(g); return g;
}
/** A long shelf board seen from the front (figures stand on it at height y), with a dark back panel. */
export function shelf(scene, { color = 0x8a5a3c, w = 70, depth = 10, y = 0, back = true } = {}) {
  const g = new THREE.Group(); const b = K.mesh(new THREE.BoxGeometry(w, 1.2, depth), new THREE.MeshStandardMaterial({ map: K.woodTex('#' + color.toString(16).padStart(6, '0'), 6), roughness: 0.6 }));
  b.position.y = y - 0.6; g.add(b);
  if (back) { const bk = K.mesh(new THREE.BoxGeometry(w, 60, 1), new THREE.MeshStandardMaterial({ color: 0x3a3240, roughness: 0.9 }), { cast: false }); bk.position.set(0, y + 29, -depth / 2 - 0.5); g.add(bk); }
  scene && scene.add(g); return g;
}
/** A row of n books starting at x0, standing at height y, depth z. */
export function books(x0, y, z, { n = 8, seed = 3, h = [9, 13] } = {}) {
  const r = K.rand(seed), g = new THREE.Group(); let x = x0; const cs = [0xb5483f, 0x2f5c8a, 0xd9a441, 0x3f7a5a, 0x7a4b8c, 0xe2ddd0];
  for (let i = 0; i < n; i++) { const bw = 1.2 + r() * 1, bh = h[0] + r() * (h[1] - h[0]); const b = K.box(bw, bh, 7, cs[Math.floor(r() * cs.length)], 0.6); b.position.set(x + bw / 2, y + bh / 2, z); g.add(b); x += bw + 0.08; }
  return g;
}
/** A window in the back wall (bottom edge at y) with a night sky and moon, plus cool moonlight. */
export function nightWindow(x, y, z, { w = 26, h = 34, moon = true } = {}) {
  const g = new THREE.Group(); const sky = K.mesh(new THREE.BoxGeometry(w, h, 0.2), new THREE.MeshBasicMaterial({ color: 0x2a3f7a }), { cast: false }); sky.position.y = h / 2; g.add(sky);
  if (moon) { const m = K.mesh(new THREE.SphereGeometry(2.6, 20, 12), new THREE.MeshBasicMaterial({ color: 0xfff3c4 }), { cast: false }); m.position.set(w * 0.25, h * 0.75, 0.3); g.add(m); }
  const fm = K.toy(0xece6dc, 0.6);
  for (const [bx, by, bw, bh] of [[0, -0.8, w + 3, 1.6], [0, h + 0.8, w + 3, 1.6], [-w / 2 - 0.8, h / 2, 1.6, h + 3], [w / 2 + 0.8, h / 2, 1.6, h + 3], [0, h / 2, 0.9, h], [0, h / 2, w, 0.9]]) { const f = K.mesh(new THREE.BoxGeometry(bw, bh, 1.2), fm); f.position.set(bx, by, 0.4); g.add(f); }
  const li = new THREE.SpotLight(0xa9c4ff, 1500, 0, Math.PI / 3, 0.6, 2); li.position.set(0, h / 2, 6); li.target.position.set(0, -h, 40); g.add(li, li.target);
  g.position.set(x, y, z); return g;
}
/** A floor lamp with a warm glowing shade and a point light. */
export function lamp(x, y, z, { color = 0xffd9a0, intensity = 400 } = {}) {
  const g = new THREE.Group(), dark = K.toy(0x30343c, 0.4);
  const base = K.mesh(new THREE.CylinderGeometry(2.2, 2.2, 0.6, 24), dark); base.position.y = 0.3;
  const pole = K.mesh(new THREE.CylinderGeometry(0.25, 0.25, 9, 12), dark); pole.position.y = 5;
  const shade = K.mesh(new THREE.CylinderGeometry(1.8, 3.2, 3.5, 28, 1, true), new THREE.MeshStandardMaterial({ color: 0xf2e6cf, emissive: color, emissiveIntensity: 0.8, side: THREE.DoubleSide }), { cast: false }); shade.position.y = 10.5;
  const li = new THREE.PointLight(color, intensity, 0, 2); li.position.y = 9.5; g.add(base, pole, shade, li); g.position.set(x, y, z); return g;
}
/** Wall/desk clock facing +z (centre at x, y, z); turn its hand with setClock(). */
export function clock(x, y, z, r = 3, color = 0xf4f1ea) {
  const g = new THREE.Group();
  const f = K.mesh(new THREE.CylinderGeometry(r, r, 0.6, 40), K.toy(color, 0.4)); f.rotation.x = Math.PI / 2;
  const rim = K.mesh(new THREE.CylinderGeometry(r * 1.08, r * 1.08, 0.5, 40), K.toy(0xe25b45, 0.3)); rim.rotation.x = Math.PI / 2; rim.position.z = -0.1;
  const hp = new THREE.Group(); hp.position.z = 0.4; const hd = K.mesh(new THREE.BoxGeometry(0.25, r * 0.8, 0.12), K.toy(0x222222, 0.3)); hd.position.y = r * 0.4; hp.add(hd);
  g.add(f, rim, hp); g.userData.hand = hp; g.position.set(x, y, z); return g;
}
export function setClock(g, turns) { g.userData.hand.rotation.z = -turns * 2 * Math.PI; }
