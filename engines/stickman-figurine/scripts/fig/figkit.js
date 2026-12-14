// Figure kit for the three.js fallback: same joints, poses and looks as figkit.py (approximate materials).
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
// Joint axes match figkit.py: x swing (forward -), z sideways (left out -), y twist; figure faces +z (the viewer).
export function figure(look = 'glossy', body, colors = {}, { accessory = null, face = null } = {}) {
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
  root.userData = { J, body, look, P };
  return root;
}
export const POSES = {  // [x, y, z] degrees in figkit.py terms: x swing, y sideways, z twist
  stand: { shoulder_L: [0, -6, 0], shoulder_R: [0, 6, 0] }, wave: { shoulder_R: [0, 150, 0], elbow_R: [0, -25, 0], shoulder_L: [0, -6, 0] },
  point: { shoulder_R: [-85, 10, 0] }, think: { shoulder_R: [-40, 18, 0], elbow_R: [-130, 0, 0], head: [8, 10, 0] },
  shrug: { shoulder_L: [-10, -45, 0], elbow_L: [-80, 0, -30], shoulder_R: [-10, 45, 0], elbow_R: [-80, 0, 30] },
  cheer: { shoulder_L: [0, -160, 0], shoulder_R: [0, 160, 0] }, sad: { spine: [14, 0, 0], neck: [18, 0, 0] },
  sit: { thigh_L: [-90, 0, 0], thigh_R: [-90, 0, 0], knee_L: [90, 0, 0], knee_R: [90, 0, 0] }, talk: { shoulder_R: [-30, 12, 0], elbow_R: [-70, 0, 0] },
  hug: { shoulder_L: [-70, -10, 0], shoulder_R: [-70, 10, 0], elbow_L: [-60, 0, 40], elbow_R: [-60, 0, -40] },
  run: { thigh_L: [-55, 0, 0], knee_L: [70, 0, 0], thigh_R: [35, 0, 0], knee_R: [95, 0, 0], shoulder_L: [50, 0, 0], shoulder_R: [-60, 0, 0], spine: [-12, 0, 0] },
};
export const walkpose = (t, sp = 1, a = 1) => { const s = Math.sin(t * 7.5 * sp); return { thigh_L: [-28 * s * a, 0, 0], thigh_R: [28 * s * a, 0, 0], knee_L: [Math.max(0, -45 * Math.sin(t * 7.5 * sp - 0.9)) * a, 0, 0], knee_R: [Math.max(0, 45 * Math.sin(t * 7.5 * sp - 0.9)) * a, 0, 0], shoulder_L: [22 * s * a, -6, 0], shoulder_R: [-22 * s * a, 6, 0] }; };
export function pose(fig, p, t = 0) {
  p = typeof p === 'string' ? POSES[p] : p; const J = fig.userData.J, b = Math.sin(t * 2.2) * 2;
  for (const k of Object.keys(J)) { const g = J[k]; if (!g.isGroup || k === 'root' || k === 'hips') continue; let [x, y, z] = p[k] || [0, 0, 0]; if (fig.userData.body === 'chibi' && k.startsWith('shoulder')) y = Math.max(-115, Math.min(115, y));  // big heads: keep raised arms clear
    // figkit.py x = swing (Blender X); y = sideways (Blender Y = three -Z); z = twist (Blender Z = three Y)
    g.rotation.set((x + (k === 'spine' ? b * 0.6 : 0)) * D, z * D, -y * D); }
}
export function face(fig, t, talk = 0, seed = 0) {
  const J = fig.userData.J; if (J.eyes) { const k = ((t + seed * 0.37) % 3.7) < 0.12 ? 0.12 : 1; J.eyes.forEach((e) => (e.scale.y = 1.15 * k)); }
  if (J.mouth) J.mouth.scale.y = 0.25 + 1.1 * Math.min(1, Math.max(0, talk));
}
export function billboard(fig, cam) { const J = fig.userData.J; if (J.billboard) J.billboard.parent.lookAt(cam.position.x, J.billboard.parent.getWorldPosition(new THREE.Vector3()).y, cam.position.z); }
export function headPoint(fig) { const J = fig.userData.J; return J.head.localToWorld(new THREE.Vector3(0, fig.userData.P.head * 2.25, 0)); }
export function cyc(scene, color = 0xece7df) { const m = new THREE.MeshStandardMaterial({ color, roughness: 0.9 }); const f = K.mesh(new THREE.PlaneGeometry(400, 400), m, { cast: false }); f.rotation.x = -Math.PI / 2; scene.add(f);
  const w = K.mesh(new THREE.CylinderGeometry(40, 40, 400, 24, 1, true, Math.PI, Math.PI / 2), m, { cast: false }); w.rotation.z = Math.PI / 2; w.material.side = THREE.DoubleSide; w.position.set(0, 40, -60); scene.add(w);
  const b = K.mesh(new THREE.PlaneGeometry(400, 160), m, { cast: false }); b.position.set(0, 120, -100); scene.add(b); }
