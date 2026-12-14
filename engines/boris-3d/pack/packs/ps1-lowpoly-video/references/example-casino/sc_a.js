import {
  THREE, mat, mesh, grp, box, geo, newCam, camKeys, handheld, setLights, pose, mixPose, P,
  clamp, lerp, ss, smoother, range, easeOutBack, easeOutCubic, easeInCubic, pop, rng, textSign, dynSign, drawText, setCol, lerpColor, canvasTex,
} from './engine.js';
import { tex as tex1, chip, chipStack, CHIP_COLS, clockMesh, spritePool } from './assets.js';
import { T2, halo, hallSet, pendantLamp, rouletteTable2, chair2, plant2, speaker, flute, bill2, ladder, cardboard, slotCab } from './assets2.js';
import { makeBoss, makeWoman, makeWaiter, makeWorker, makeNPC, P2 } from './char2.js';

export const wp = (o) => { o.updateWorldMatrix(true, false); return new THREE.Vector3().setFromMatrixPosition(o.matrixWorld); };
export const V = (x, y, z) => new THREE.Vector3(x, y, z);
export function base(fov = 45, clear = 0) { const scene = new THREE.Scene(); scene.userData.clear = clear; return { scene, cam: newCam(fov) }; }
export const HERO = { x: 0.55, z: 1.5 }; // woman's seat at the hero roulette table (table index 4)
export function seatWoman(w, x = HERO.x, z = HERO.z) { w.root.position.set(x, 0.02, z); w.root.rotation.y = Math.PI; }
export function floaters(items, lt, t0, c, o = {}) {
  const r = rng(o.seed ?? 1);
  items.forEach((m, i) => {
    const ph = r() * 6.28, sp = 0.6 + r() * 0.6, rad = (o.rad ?? 0.4) * (0.5 + r() * 0.8), life = o.life ?? 1.4;
    let p = (lt - t0 - i * (o.every ?? 0.12)) / life; if (o.loop && p > 0) p %= 1;
    if (p < 0 || p > 1) { m.visible = false; return; } m.visible = true;
    const a = ph + p * 1.5; m.position.set(c.x + Math.cos(a) * rad, c.y + p * (o.rise ?? 0.8) * sp, c.z + Math.sin(a) * rad);
    m.scale.setScalar(Math.max(0.01, Math.sin(Math.min(1, p * 4) * Math.PI / 2) * (1 - Math.max(0, p - 0.8) * 5) * (o.scale ?? 1)));
    if (o.cam) m.quaternion.copy(o.cam.quaternion);
  });
}
// standalone forearm + hand (for inserts)
export function armProp(parent, skin = 0xf2c8a8, sleeve = null) {
  const g = grp(parent); const ms = mat(skin);
  mesh(geo.cyl(0.04, 0.034, 0.34, 6), sleeve ? mat(sleeve) : ms, 0, 0.17, 0, g).rotation.x = 0;
  const hand = grp(g, 0, 0.36, 0);
  box(hand, 0.075, 0.08, 0.03, ms, 0, 0.02, 0);
  const fingers = [];
  for (let f = 0; f < 4; f++) { const fg = grp(hand, -0.027 + f * 0.018, 0.06, 0); box(fg, 0.015, 0.055, 0.018, ms, 0, 0.025, 0); fingers.push(fg); }
  const th = box(hand, 0.018, 0.045, 0.018, ms, 0.042, 0.02, 0.018); th.rotation.z = -0.5;
  return { g, hand, fingers };
}
export function officeV2(scene) {
  const g = grp(scene);
  const fl = mesh(geo.plane(10, 10, 5, 5), mat(0xffffff, { map: tex1.planks(), rep: [4, 4] }), 0, 0, 0, g); fl.rotation.x = -Math.PI / 2;
  const rug = mesh(geo.plane(4.4, 3.2), mat(0xffffff, { map: T2.carpet(), rep: [2, 1.5] }), 0, 0.005, 0.5, g); rug.rotation.x = -Math.PI / 2;
  const wm = (w) => mat(0xffffff, { map: T2.panelWood(), rep: [w, 1.6] });
  const w1 = mesh(geo.plane(10, 3.6), wm(10), 0, 1.8, -2.6, g);
  const w2 = mesh(geo.plane(10, 3.6), wm(10), -4, 1.8, 0, g); w2.rotation.y = Math.PI / 2;
  const w3 = mesh(geo.plane(10, 3.6), wm(10), 4, 1.8, 0, g); w3.rotation.y = -Math.PI / 2;
  const ce = mesh(geo.plane(10, 10), mat(0x141010), 0, 3.6, 0, g); ce.rotation.x = Math.PI / 2;
  // TV with roulette broadcast
  const tv = grp(g, 0, 2.25, -2.55);
  box(tv, 1.9, 1.1, 0.08, 0x080808, 0, 0, 0);
  mesh(geo.plane(1.8, 1.0), mat(0xffffff, { map: T2.tvRoulette(), unlit: true, fogAmt: 0 }), 0, 0, 0.045, tv);
  // desk
  const dw = mat(0xffffff, { map: tex1.wood('#3a1a0c', '#2a1006'), rep: [3, 1] });
  box(g, 2.4, 0.08, 1.1, dw, 0, 0.78, 0); box(g, 2.3, 0.72, 0.06, dw, 0, 0.4, 0.5);
  box(g, 0.5, 0.72, 1.0, dw, -0.9, 0.38, 0); box(g, 0.5, 0.72, 1.0, dw, 0.9, 0.38, 0);
  box(g, 2.42, 0.02, 1.12, 0x1a3a1a, 0, 0.825, 0);
  for (let i = 0; i < 3; i++) box(g, 0.4, 0.02, 0.02, 0xd8b040, -0.9, 0.2 + i * 0.22, 0.51);
  const r = rng(4);
  for (let i = 0; i < 5; i++) chipStack(g, 3 + (r() * 8 | 0), CHIP_COLS[i % 5], 0.3 + (i % 3) * 0.1, 0.83, 0.1 + Math.floor(i / 3) * 0.12, 0.035, i);
  for (let i = 0; i < 4; i++) { const b = bill2(g); b.position.set(-0.3 + r() * 0.3, 0.832 + i * 0.002, 0.15 + r() * 0.2); b.rotation.y = r() * 3; }
  const ash = mesh(geo.cyl(0.07, 0.06, 0.03, 8), mat(0x404048), 0.7, 0.845, -0.2, g);
  // chair
  const ch = grp(g, 0, 0, -0.75); const lea = mat(0x3a0e0a);
  box(ch, 0.7, 0.14, 0.6, lea, 0, 0.5, 0); box(ch, 0.74, 1.1, 0.16, lea, 0, 1.05, -0.3); box(ch, 0.1, 0.25, 0.5, lea, -0.38, 0.68, 0); box(ch, 0.1, 0.25, 0.5, lea, 0.38, 0.68, 0);
  for (const [x, z] of [[-3.2, -2.0], [3.2, -2.0]]) plant2(g, x, z, 1.4);
  const lamp = pendantLamp(g, 0, 2.6, 1.0, { rod: 0.6 });
  box(g, 1.2, 1.6, 0.4, 0x2a1408, -2.7, 0.8, -2.35);
  const books = canvasTex(16, 16, (x) => { const r2 = rng(3); for (let i = 0; i < 16; i += 2) { x.fillStyle = ['#6a1a1a', '#1a3a6a', '#2a5a2a', '#8a6a2a'][(r2() * 4) | 0]; x.fillRect(i, 0, 2, 7); x.fillRect(i, 8, 2, 7); } });
  mesh(geo.plane(1.1, 1.4), mat(0xffffff, { map: books }), -2.7, 0.85, -2.14, g);
  return { g, lamp };
}

export function smoke(parent, n = 10) {
  const items = []; for (let i = 0; i < n; i++) { const m = mesh(geo.plane(0.12, 0.12), mat(0xa8a8b0, { map: T2.glow(), blend: true, unlit: true, opacity: 0.5, fogAmt: 0.2 }), 0, -9, 0, parent); m.userData.bb = true; items.push(m); }
  return { items, update(t, src, on = 1) { items.forEach((m, i) => { const r = rng(i * 7 + 3); const life = 1.6 + r() * 0.8; const p = ((t + i * life / n) % life) / life; m.visible = on > 0; m.position.set(src.x + Math.sin(p * 4 + i) * 0.04 * p + r() * 0.05 * p, src.y + p * 0.55, src.z + Math.cos(p * 3 + i) * 0.04 * p); m.scale.setScalar(0.4 + p * 2.2); m.material.uniforms.uOpacity.value = 0.45 * Math.sin(Math.min(1, p * 3) * Math.PI / 2) * (1 - p) * on; }); } };
}
export function cigarProp(parent) { const g = grp(parent); mesh(geo.cyl(0.011, 0.012, 0.15, 5), mat(0x5a3016), 0, 0, 0, g).rotation.z = Math.PI / 2; mesh(geo.cyl(0.013, 0.013, 0.01, 5), mat(0xd8b040), 0.03, 0, 0, g).rotation.z = Math.PI / 2; const ember = mat(0xff5010, { unlit: true }); mesh(geo.cyl(0.012, 0.012, 0.01, 5), ember, -0.078, 0, 0, g).rotation.z = Math.PI / 2; const h = halo(g, -0.08, 0, 0, 0.08, 0x803010); return { g, ember, h }; }
// ---------------------------------------------------------------- shots
const A = { start: 0, build() {
  const { scene, cam } = base(40); const off = officeV2(scene);
  const b = makeBoss(); scene.add(b.root); b.root.position.set(0, 0.02, -0.7);
  const cg = cigarProp(scene); const sm = smoke(scene, 12);
  return { scene, camera: cam, update(lt) {
    setLights({ amb: 0x1c1616, sky: 0x201818, ground: 0x0a0606, dirs: [{ dir: [0.2, -1, -0.3], col: 0x3a3028 }], pts: [{ pos: [0, 2.0, 0.2], col: 0xffc080, range: 3.6 }, { pos: [0, 2.2, -2.2], col: 0x40a060, range: 2.4 }], fog: 0x060404, fogNear: 5, fogFar: 12 });
    pose(b, { ...P2.sit(), ...P.idle(lt), lsx: -0.9, rsx: -1.0 - Math.max(0, Math.sin(lt * 2 - 1)) * 0.5, lex: -0.8, rex: -1.2 - Math.max(0, Math.sin(lt * 2 - 1)) * 0.6, lsz: -0.2, rsz: 0.2, hy: -0.4 });
    b.setFace('smug', lt);
    const hp = wp(b.arms[1].hand); cg.g.position.set(hp.x - 0.02, hp.y + 0.02, hp.z + 0.04); cg.g.rotation.y = 0.8; sm.update(lt, V(hp.x - 0.06, hp.y + 0.03, hp.z + 0.1));
    camKeys(cam, lt, [[0, [0.6, 1.8, 5.4], [0, 1.3, -0.7], 40], [1.5, [0.4, 1.7, 4.4], [0, 1.35, -0.7], 38]]);
    handheld(cam, lt, 0.5);
  } };
} };
const B = { start: 1.5, build() {
  const { scene, cam } = base(34); officeV2(scene);
  const b = makeBoss(); scene.add(b.root); b.root.position.set(0, 0.02, -0.7);
  const cg = grp(scene); const cig = mesh(geo.cyl(0.011, 0.012, 0.15, 5), mat(0x5a3016), 0, 0, 0, cg); cig.rotation.z = Math.PI / 2; mesh(geo.cyl(0.013, 0.013, 0.01, 5), mat(0xd8b040), 0.03, 0, 0, cg).rotation.z = Math.PI / 2;
  const ember = mat(0xff5010, { unlit: true }); mesh(geo.cyl(0.012, 0.012, 0.01, 5), ember, -0.078, 0, 0, cg).rotation.z = Math.PI / 2;
  const larm = armProp(scene, 0xe6b08c, 0x16161c); const lighter = grp(scene); box(lighter, 0.03, 0.05, 0.015, 0xc0c0c8, 0, 0, 0); const flame = mesh(geo.cone(0.012, 0.045, 5), mat(0xffc040, { unlit: true }), 0, 0.05, 0, lighter);
  const sm = smoke(scene, 12);
  const fan = grp(scene); for (let i = 0; i < 5; i++) { const bb = bill2(fan); bb.rotation.set(Math.PI / 2, 0, -0.5 + i * 0.25); bb.position.set(0.04, 0.03, i * 0.002); }
  return { scene, camera: cam, update(lt) {
    const fl = lt < 0.9 ? 1 : 0;
    setLights({ amb: 0x181212, sky: 0x201818, ground: 0x0a0606, dirs: [{ dir: [0.2, -1, -0.3], col: 0x302820 }], pts: [{ pos: [0, 2.0, 0.2], col: 0xffc080, range: 3.4 }, { pos: [-0.12, 1.55, -0.35], col: fl ? 0xff9030 : 0x401808, range: 0.9 }], fog: 0x060404, fogNear: 4, fogFar: 10 });
    pose(b, { ...P2.sit(), hy: -0.4, rsx: 0, rex: -0.2, rsz: 0.1, lsx: -0.9, lex: -1.0, lsz: 0.35, nx: 0.08 });
    b.setFace(lt < 0.4 ? 'smug' : 'worried', lt);
    const head = wp(b.head);
    cg.position.set(head.x - 0.02, head.y - 0.085, head.z + 0.17); cg.rotation.y = 1.0; cg.updateMatrixWorld(true); const tip = cg.localToWorld(V(-0.08, 0, 0));
    lighter.position.set(tip.x, tip.y - 0.075, tip.z); larm.g.position.set(tip.x + 0.02, tip.y - 0.46, tip.z + 0.03); larm.g.rotation.set(0.15, 0, 0.1); larm.g.visible = lt < 1.0; larm.fingers.forEach(f => f.rotation.x = 1.3); lighter.visible = lt < 1.0; flame.scale.set(1, 1 + Math.sin(lt * 40) * 0.2, 1);
    const lh = wp(b.arms[0].hand); fan.position.copy(lh); fan.lookAt(cam.position);
    setCol(ember, lt < 0.4 ? 0x6a2008 : 0xff5010);
    sm.update(lt, tip, range(lt, 0.4, 0.7));
    camKeys(cam, lt, [[0, [0.3, 1.38, 0.3], [0, 1.28, -0.7], 34], [1.05, [0.22, 1.36, 0.12], [0, 1.28, -0.7], 32]]);
    handheld(cam, lt, 1);
  } };
} };
// hall helper
export function hallShot(o = {}) {
  const { scene, cam } = base(o.fov ?? 45);
  const h = hallSet(scene, o);
  return { scene, cam, h };
}
const C = { start: 2.55, whipOut: 1, build() {
  const { scene, cam, h } = hallShot({ freeSeats: [17, 18], seed: 4, windowsOpen: true });
  const loser = makeNPC(77); scene.add(loser.root);
  const chips = chipStack(scene, 10, CHIP_COLS[1], 1.1, 0.79, 0.95, 0.04, 3);
  return { scene, camera: cam, update(lt) {
    h.light(V(1, 1, 2), { warm: 0, win: 1 }); h.update(lt);
    const up = range(lt, 1.0, 1.4);
    const walkT = Math.max(0, lt - 1.35);
    if (lt < 1.35) { loser.root.position.set(1.1, 0.02, 1.55); loser.root.rotation.y = Math.PI; pose(loser, mixPose({ ...P2.sit(), rsx: -1, lsx: -1, lex: -0.8, rex: -0.8, nx: 0.3 }, { ...P.idle(lt), ...P.slump() }, ss(up))); }
    else { loser.root.position.set(1.1 + walkT * 1.0, 0.02, 1.55 + walkT * 0.7); loser.root.rotation.y = 0.95; pose(loser, { ...P.walk(walkT, 0.9, 0.8), spx: 0.25, nx: 0.3 }); }
    loser.setFace(lt < 0.4 ? 'neutral' : 'sad', lt);
    const sw = easeInCubic(range(lt, 0.3, 0.8)); chips.position.set(1.1, 0.79, lerp(0.95, -0.2, sw)); chips.visible = sw < 1;
    camKeys(cam, lt, [[0, [0.2, 2.1, 6.6], [1.2, 1.0, 1.4], 44], [2.35, [0.5, 1.9, 5.8], [1.8, 1.0, 2.0], 42]]);
    handheld(cam, lt, 0.6);
  } };
} };
const D = { start: 4.9, whipIn: 1, build() {
  const { scene, cam, h } = hallShot({ seed: 4, windowsOpen: true });
  const b = makeBoss(); scene.add(b.root); b.root.position.set(2.2, 0, 3.0); b.root.rotation.y = 0.3;
  return { scene, camera: cam, update(lt) {
    h.light(V(2.2, 1, 3), { warm: 0, win: 1 }); h.update(lt);
    pose(b, { ...P.idle(lt), ...P.rub(lt), spx: 0.08, nx: 0.05 }); b.setFace(lt < 0.3 ? 'smug' : 'evil', lt);
    camKeys(cam, lt, [[0, [2.6, 1.75, 4.8], [2.2, 1.55, 3.0], 40], [1.25, [2.5, 1.7, 4.3], [2.2, 1.6, 3.0], 38]]);
    handheld(cam, lt, 0.6);
  } };
} };
const E = { start: 6.15, build() {
  const { scene, cam } = base(48);
  const g = grp(scene);
  const wl = mesh(geo.plane(10, 5, 5, 3), mat(0xffffff, { map: T2.plaster(), rep: [6, 3] }), 0, 2.5, 0, g);
  const fl = mesh(geo.plane(10, 8), mat(0xffffff, { map: T2.carpet(), rep: [5, 4] }), 0, 0, 3, g); fl.rotation.x = -Math.PI / 2;
  const rt = rouletteTable2(g, -0.3, 2.6);
  const clk = clockMesh(g, -0.6, 2.95, 0.05, 0.28);
  const lad = ladder(g, 0.55, 0.55, 2.8);
  const w = makeWorker(); scene.add(w.root);
  const bx = cardboard(g, -1.25, 2.3, 0.3, 0.9);
  box(g, 0.6, 0.04, 0.3, 0x6a6a70, -1.25, 2.28, 0.25); box(g, 0.04, 0.3, 0.04, 0x6a6a70, -1.25, 2.12, 0.1);
  return { scene, camera: cam, update(lt) {
    setLights({ amb: 0x404048, sky: 0x606068, ground: 0x201010, dirs: [{ dir: [0.3, -1, -0.5], col: 0x9090a0 }], pts: [{ pos: [0, 3.5, 1.5], col: 0xd0d0e0, range: 4 }], fog: 0x202024, fogNear: 6, fogFar: 14 });
    rt.update(lt);
    // worker stands on ladder rung
    w.root.position.set(0.5, 1.2, 0.7); w.root.rotation.y = Math.PI - 0.5;
    const grab = range(lt, 0.1, 0.45), move = ss(range(lt, 0.45, 0.95));
    pose(w, { ...P.idle(lt), rsx: -2.4 + move * 0.6, rsz: -0.6 - move * 0.7, rex: -0.5, lsx: -2.2, lsz: 0.2, lex: -0.6, spy: -0.3 - move * 0.4, ny: -0.3 - move * 0.3, lhx: -0.4, lkx: 0.5 });
    w.setFace('determined', lt);
    const hand = wp(w.arms[1].hand);
    if (lt < 0.4) clk.g.position.set(-0.6, 2.95, 0.05); else { const k = ss(range(lt, 0.4, 1.0)); clk.g.position.lerpVectors(V(hand.x, hand.y, hand.z + 0.05), V(-1.25, 2.55, 0.3), k); if (k < 0.01) clk.g.position.set(hand.x, hand.y, hand.z + 0.05); clk.g.rotation.set(-k * 1.2, 0, 0); }
    clk.set(10.2 + lt * 0.01);
    camKeys(cam, lt, [[0, [0.2, 1.4, 4.2], [-0.2, 2.35, 0], 48], [1.27, [0.05, 1.45, 3.9], [-0.3, 2.4, 0], 46]]);
    handheld(cam, lt, 0.6);
  } };
} };
const F = { start: 7.42, build() {
  const { scene, cam, h } = hallShot({ seed: 6, crowd: 0.3, windowsOpen: true });
  return { scene, camera: cam, update(lt) {
    const times = [0.1, 0.35, 0.6, 0.8];
    let open = 0; h.windows.forEach((w, i) => { const d = lt - times[i]; w.closed = d > 0; const f = clamp(d / 0.12); w.cover.scale.set(1, Math.max(0.01, f), 1); w.cover.position.y = (1 - f) * 1.0; open += 1 - (d > 0 ? f : 0); });
    h.windows.forEach(w => { w.cover.visible = w.closed; });
    const k = open / 4;
    h.light(V(9, 1, 0), { warm: 0, win: k, panels: 0.15 + k * 0.85 }); h.windows.forEach(w => { w.cover.visible = w.closed; }); h.update(lt);
    camKeys(cam, lt, [[0, [3.0, 1.9, 1.5], [13, 2.0, 0.5], 60], [1.08, [3.5, 1.9, 1.3], [13, 2.0, 0.3], 58]], { shake: lt > 0.1 ? Math.max(0, 1 - ((lt - 0.1) % 0.25) * 8) * 1.2 : 0 });
  } };
} };
// top-down floor plan: tables slide into a maze
const G = { start: 8.5, build() {
  const { scene, cam, h } = hallShot({ seed: 8, layout: [], walkers: 0, fov: 50 });
  h.g.children.forEach(c => { if (c.position.y > 3.0) c.visible = false; });
  // perfect maze on a 7x6 grid (cells 2.8m), deterministic DFS
  const CW = 2.8, NX = 7, NZ = 6, x0 = -NX * CW / 2, z0 = -NZ * CW / 2;
  const r = rng(21); const vis = new Set(); const open = new Set();
  const key = (i, j) => i + ',' + j; const stack = [[3, 5]]; vis.add(key(3, 5));
  while (stack.length) { const [i, j] = stack[stack.length - 1]; const nb = [[1, 0], [-1, 0], [0, 1], [0, -1]].map(([dx, dz]) => [i + dx, j + dz]).filter(([a2, b2]) => a2 >= 0 && b2 >= 0 && a2 < NX && b2 < NZ && !vis.has(key(a2, b2)));
    if (!nb.length) { stack.pop(); continue; } const [ni, nj] = nb[(r() * nb.length) | 0]; open.add([key(i, j), key(ni, nj)].sort().join('|')); vis.add(key(ni, nj)); stack.push([ni, nj]); }
  const walls = [];
  for (let i = 0; i < NX; i++) for (let j = 0; j < NZ; j++) {
    if (i < NX - 1 && !open.has([key(i, j), key(i + 1, j)].sort().join('|'))) walls.push([x0 + (i + 1) * CW, z0 + (j + 0.5) * CW, Math.PI / 2]);
    if (j < NZ - 1 && !open.has([key(i, j), key(i, j + 1)].sort().join('|'))) walls.push([x0 + (i + 0.5) * CW, z0 + (j + 1) * CW, 0]);
  }
  for (let i = 0; i < NX; i++) { walls.push([x0 + (i + 0.5) * CW, z0, 0]); if (i !== 3) walls.push([x0 + (i + 0.5) * CW, -z0, 0]); }
  for (let j = 0; j < NZ; j++) { walls.push([x0, z0 + (j + 0.5) * CW, Math.PI / 2]); walls.push([-x0, z0 + (j + 0.5) * CW, Math.PI / 2]); }
  const tabs = walls.map((w, k) => { const t = rouletteTable2(h.g, 0, 0); const col = k % 8, row = Math.floor(k / 8); return { t, w, from: [-9.1 + col * 2.6, -8 + row * 2.3], d: r() * 0.9 }; });
  const lost = makeWoman(); scene.add(lost.root);
  const arrow = textSign('?', { px: 3, color: '#ffe040', outline: '#000', h: 0.6 }); scene.add(arrow);
  return { scene, camera: cam, update(lt) {
    setLights({ amb: 0x6a5048, sky: 0x8a7068, ground: 0x302018, dirs: [{ dir: [0.3, -1, 0.4], col: 0x9a8070 }], pts: [{ pos: [0, 5, 0], col: 0x805030, range: 14 }], fog: 0x100808, fogNear: 30, fogFar: 60 });
    h.update(lt);
    tabs.forEach(o => { const u = smoother(range(lt, 0.3 + o.d, 1.3 + o.d)); o.t.g.position.set(lerp(o.from[0], o.w[0] - 0.2 * Math.cos(o.w[2]), u), Math.sin(u * Math.PI) * 0.15, lerp(o.from[1], o.w[1], u)); o.t.g.rotation.y = lerp(0, o.w[2], u); o.t.update(lt); });
    const wk = Math.max(0, lt - 2.1); lost.root.position.set(0.0, 0, 8.4 - Math.min(wk, 0.6) * 1.2); lost.root.rotation.y = Math.PI + Math.sin(lt * 3) * 0.6 * range(lt, 2.4, 2.6);
    pose(lost, wk < 0.6 ? P.walk(wk, 1.1, lt > 2.1 ? 1 : 0) : { ...P.idle(lt), ...P.shrug() }); lost.setFace('confused', lt);
    arrow.visible = lt > 2.5; arrow.position.set(0, 2.6, 7.7); arrow.scale.setScalar(Math.max(0.01, pop(lt, 2.5)));
    const zoom = smoother(range(lt, 1.9, 2.95));
    cam.position.set(lerp(0, 0, zoom), lerp(21, 7.5, zoom), lerp(0.5, 11.5, zoom)); cam.up.set(0, 0, -1); cam.lookAt(lerp(0, 0, zoom), 0, lerp(0, 6.5, zoom)); if (zoom < 0.02) cam.rotateZ(lt * 0.05);
    arrow.quaternion.copy(cam.quaternion);
  } };
} };
const H1 = { start: 11.45, build() {
  const { scene, cam, h } = hallShot({ seed: 9 });
  const t = h.tables[4];
  return { scene, camera: cam, update(lt) {
    h.light(V(0, 1, 0.5), { warm: 0.2, win: 0 }); h.update(lt);
    t.t.update(lt * 2.5, 1.8);
    const a = lt * 1.2;
    const c = V(0.5 - 1.25, 0.9, 0.5);
    cam.position.set(c.x + Math.cos(a) * 0.75, 1.75 - lt * 0.1, c.z + Math.sin(a) * 0.75); cam.up.set(0, 1, 0); cam.lookAt(c.x, 0.85, c.z); cam.rotateZ(Math.sin(lt * 2) * 0.15);
    if (cam.fov !== 50) { cam.fov = 50; cam.updateProjectionMatrix(); }
    return { blur: 4, shutter: 0.05 };
  } };
} };
const H2 = { start: 12.9, build() {
  const { scene, cam, h } = hallShot({ seed: 9, freeSeats: [17] });
  const w = makeWoman(); scene.add(w.root); w.root.position.set(0.5, 0, 3.2);
  const clocks = []; for (let i = 0; i < 4; i++) clocks.push(clockMesh(scene, 0, 0, 0, 0.18));
  return { scene, camera: cam, update(lt) {
    h.light(V(0.5, 1, 3), { warm: 0.2, win: 0 }); h.update(lt);
    const dz = range(lt, 0.3, 1.0);
    pose(w, { ...P.idle(lt), ny: Math.sin(lt * 2.5) * 0.6 * (1 - dz), nz: Math.sin(lt * 3) * 0.2 * dz, spz: Math.sin(lt * 3 + 1) * 0.08 * dz, lsz: -0.3, rsz: 0.3, lex: -0.4, rex: -0.4 });
    w.root.rotation.y = lt * 0.6;
    w.setFace(lt < 0.5 ? 'confused' : 'dizzy', lt);
    clocks.forEach((c, i) => { const a = i / 4 * 6.28 + lt * 1.3; c.g.position.set(0.5 + Math.cos(a) * 0.7, 2.1 + Math.sin(lt * 2 + i) * 0.1, 3.2 + Math.sin(a) * 0.7); c.g.lookAt(cam.position); c.set(lt * (4 + i) * (i % 2 ? 1 : -1)); });
    const a = lt * 1.1 + 0.4, rr = lerp(2.2, 1.6, range(lt, 0, 1.5));
    cam.position.set(0.5 + Math.sin(a) * rr, 1.75 + Math.sin(lt * 1.5) * 0.1, 3.2 + Math.cos(a) * rr); cam.up.set(0, 1, 0); cam.lookAt(0.5, 1.55, 3.2); cam.rotateZ(Math.sin(lt * 2.2) * 0.2 * dz);
    if (cam.fov !== 42) { cam.fov = 42; cam.updateProjectionMatrix(); }
    return { fade: range(lt, 1.3, 1.55) * 0.3, blur: 1 + Math.round(range(lt, 0.4, 1.3) * 7), shutter: 0.02 + range(lt, 0.4, 1.4) * 0.22 };
  } };
} };
const I = { start: 14.45, build() {
  const { scene, cam, h } = hallShot({ seed: 10, freeSeats: [17] });
  const w = makeWoman(); scene.add(w.root); seatWoman(w);
  return { scene, camera: cam, update(lt) {
    h.light(V(0.5, 1, 0.8), { warm: 0.15, win: 0 }); h.update(lt);
    pose(w, { ...P2.sit(), lsx: -0.9, rsx: -0.9, lex: -0.9, rex: -0.9, nx: 0.1, ny: Math.sin(lt) * 0.2 });
    w.setFace('neutral', lt);
    camKeys(cam, lt, [[0, [-2.6, 2.3, 5.0], [0.6, 1.0, 0.9], 42], [3.45, [-0.9, 1.8, 3.4], [0.6, 1.1, 0.9], 40]]);
    handheld(cam, lt, 0.5);
  } };
} };
// POV: money on felt -> chips
const J = { start: 17.9, build() {
  const { scene, cam, h } = hallShot({ seed: 10, freeSeats: [17] });
  const arm = armProp(scene, 0xf2c8a8); const bill = bill2(scene);
  const deal = armProp(scene, 0xe0a882, 0xf0f0f0);
  const stack = chipStack(scene, 6, CHIP_COLS[0], 0, 0, 0, 0.04, 2);
  return { scene, camera: cam, update(lt) {
    h.light(V(0.5, 1, 0.5), { warm: 0.15, win: 0 }); h.update(lt);
    const inn = ss(range(lt, 0.0, 0.5)), out = ss(range(lt, 0.9, 1.3));
    arm.g.position.set(0.7, 0.83, lerp(1.4, 0.75, inn) + out * 0.5); arm.g.rotation.set(-Math.PI / 2 + 0.1, 0.3, 0);
    arm.fingers.forEach(f => f.rotation.x = lerp(-0.2, 0.3, inn));
    const bx = lt < 0.9 ? 1 : 0;
    const handP = wp(arm.hand);
    if (lt < 0.55) bill.position.set(handP.x, 0.83, handP.z - 0.03); else bill.position.set(0.7 - 0.05, 0.791, 0.4 - ss(range(lt, 1.1, 1.6)) * 0.9);
    bill.rotation.set(0, 0.3, 0);
    const dIn = ss(range(lt, 1.0, 1.35)), dOut = ss(range(lt, 1.55, 1.9));
    deal.g.position.set(0.8, 0.83, lerp(-0.4, 0.2, dIn) - dOut * 0.6); deal.g.rotation.set(Math.PI / 2 - 0.1, Math.PI + 0.2, 0);
    stack.visible = lt > 1.15; stack.position.set(0.75, 0.79, lerp(0.2, 0.42, dIn));
    cam.position.set(0.72, 1.55, 0.72); cam.up.set(0, 0, -1); cam.lookAt(0.72, 0.78, 0.5); if (cam.fov !== 50) { cam.fov = 50; cam.updateProjectionMatrix(); }
    handheld(cam, lt, 0.4);
  } };
} };
const K = { start: 19.85, whipOut: -1, build() {
  const { scene, cam, h } = hallShot({ seed: 11, freeSeats: [16, 17, 18] });
  h.dealers.forEach(d => { if (Math.abs(d.root.position.x - 0.8) < 0.2 && Math.abs(d.root.position.z + 0.45) < 0.2) d.root.visible = false; });
  const w = makeWoman(); scene.add(w.root); seatWoman(w);
  const sl = chipStack(scene, 7, CHIP_COLS[0], 0, 0, 0, 0.04, 1), sr = chipStack(scene, 7, CHIP_COLS[1], 0, 0, 0, 0.04, 2);
  const disp = dynSign(0.5, 0.16, 48, 16, (x, ww, hh, k) => { x.fillStyle = '#081018'; x.fillRect(0, 0, ww, hh); x.fillStyle = '#40c0ff'; x.fillRect(0, 0, ww, 1); x.fillRect(0, hh - 1, ww, 1); drawText(x, k, ww / 2, 5, 1, '#ff6060', 'center'); });
  scene.add(disp);
  const qs = spritePool(scene, 5, tex1.qmark(), 0.09);
  return { scene, camera: cam, update(lt) {
    h.light(V(0.5, 1, 1), { warm: 0.15, win: 0, extra: { pos: [0.55, 1.4, 0.7], col: 0x806050, range: 1.6 } }); h.update(lt);
    const look = Math.sin(lt * 1.3);
    pose(w, { ...P2.sit(), lsx: -1.2, rsx: -1.2, lex: -0.7, rex: -0.7, lsz: 0.05 + look * 0.05, rsz: -0.05 + look * 0.05, nx: 0.35, ny: look * 0.35 });
    w.setFace(lt < 1.0 ? 'neutral' : lt < 3.5 ? 'confused' : 'worried', lt, { look: [Math.round(look), 1] });
    sl.position.copy(wp(w.arms[0].hand)).add(V(0, 0.02, 0)); sr.position.copy(wp(w.arms[1].hand)).add(V(0, 0.02, 0));
    disp.userData.set(lt < 1.5 ? '$' + (2400 - Math.floor(lt * 300)) : lt < 3.5 ? '$' + ((Math.floor(lt * 14) * 7919) % 9000) : '$ ???');
    disp.position.set(0.55, 2.05, 1.5); disp.lookAt(cam.position); disp.visible = lt > 0.8; disp.scale.setScalar(Math.max(0.01, pop(lt, 0.8)));
    floaters(qs, lt, 1.5, V(0.55, 1.85, 1.5), { every: 0.4, life: 1.8, rad: 0.25, rise: 0.4, cam, loop: true });
    camKeys(cam, lt, [[0, [0.55, 1.3, 0.1], [0.55, 1.2, 1.5], 42], [5.3, [0.55, 1.3, 0.5], [0.55, 1.28, 1.5], 38]]);
    handheld(cam, lt, 0.6);
  } };
} };
const L = { start: 25.15, whipIn: -1, build() {
  const { scene, cam, h } = hallShot({ seed: 12, freeSeats: [17] });
  const w = makeWoman(); scene.add(w.root);
  return { scene, camera: cam, update(lt) {
    h.light(V(2, 1, 4), { warm: 0.15, win: 0 }); h.update(lt);
    const up = range(lt, 0, 0.5), wt = Math.max(0, lt - 0.5);
    if (lt < 0.5) { seatWoman(w); pose(w, mixPose({ ...P2.sit() }, P.idle(lt), ss(up))); }
    else { w.root.position.set(0.55 + wt * 0.9, 0, 1.6 + wt * 1.3); w.root.rotation.y = 0.6; pose(w, P.walk(wt, 1.0)); }
    w.setFace('determined', lt);
    const p = w.root.position;
    cam.position.set(p.x - 0.3, 1.75, p.z - 2.2); cam.up.set(0, 1, 0); cam.lookAt(p.x + 0.8, 1.3, p.z + 3); if (cam.fov !== 50) { cam.fov = 50; cam.updateProjectionMatrix(); }
    handheld(cam, lt, 0.8);
  } };
} };
const M = { start: 27.15, build() {
  const { scene, cam, h } = hallShot({ seed: 12 });
  const w = makeWoman(); scene.add(w.root); w.root.position.set(2.6, 0, 5.0); w.root.rotation.y = 0.6;
  const wt = makeWaiter(); scene.add(wt.root);
  const b = makeBoss(); scene.add(b.root);
  const tray = grp(scene); mesh(geo.cyl(0.2, 0.2, 0.012, 12), mat(0xc0c0c8), 0, 0, 0, tray);
  const fl = [0, 1, 2, 3].map(i => { const f = flute(tray, 1); f.g.position.set(Math.cos(i * 1.57) * 0.1, 0.006, Math.sin(i * 1.57) * 0.1); return f; });
  const hand = flute(scene, 1);
  const hearts = spritePool(scene, 6, tex1.heart(), 0.14);
  return { scene, camera: cam, update(lt) {
    h.light(V(3, 1, 6), { warm: 0.2, win: 0 }); h.update(lt);
    const stop = range(lt, 0, 0.6);
    w.root.position.set(2.6 + stop * 0.4, 0, 5.0 + stop * 0.55);
    wt.root.position.set(lerp(5.2, 3.75, easeOutCubic(range(lt, 0.2, 0.8))), 0, 6.5); wt.root.rotation.y = -2.3;
    b.root.position.set(lerp(1.6, 2.35, easeOutCubic(range(lt, 0.4, 1.0))), 0, 6.75); b.root.rotation.y = 2.8;
    const take = range(lt, 1.85, 2.2), sip = range(lt, 2.4, 2.8) * (1 - range(lt, 3.3, 3.6));
    pose(w, lt < 0.6 ? P.walk(lt, 1.0, 1 - stop) : { ...P.idle(lt), ...(take < 1 ? P.holdOutR(take) : P.drinkR(sip)) });
    pose(wt, lt < 0.8 ? { ...P.walk(lt, 1.1, 0.7), lsx: -1.3, lex: -0.4 } : { ...P.idle(lt), lsx: -1.3, lex: -0.4, lsz: 0.15 });
    pose(b, lt < 1.0 ? P.walk(lt, 1.0, 0.7) : { ...P.idle(lt), rsx: -0.8, rsz: 0.4, rex: -0.6 });
    w.setFace(lt < 1.0 ? 'determined' : lt < 2.2 ? 'shock' : lt < 2.6 ? 'smile' : 'love', lt);
    wt.setFace('smile', lt); b.setFace(lt < 2 ? 'smile' : 'smug', lt);
    const lp = wp(wt.arms[0].hand); tray.position.set(lp.x, lp.y + 0.06, lp.z);
    fl[0].g.visible = take < 0.3;
    const rp = wp(w.arms[1].hand); hand.g.visible = take >= 0.3; hand.g.position.set(rp.x, rp.y - 0.04, rp.z);
    floaters(hearts, lt, 3.0, V(w.root.position.x, 2.0, w.root.position.z), { every: 0.12, rad: 0.3, cam });
    camKeys(cam, lt, [[0, [3.6, 1.7, 3.0], [3.0, 1.4, 6.0], 44], [4.1, [3.4, 1.7, 3.9], [3.0, 1.5, 6.0], 40]]);
    handheld(cam, lt, 0.5);
  } };
} };
const N = { start: 31.25, build() {
  const { scene, cam, h } = hallShot({ seed: 13 });
  const w = makeWoman(); scene.add(w.root); w.root.position.set(3.0, 0, 5.5); w.root.rotation.y = 0.9;
  const f = flute(scene, 1);
  const meter = dynSign(0.34, 0.12, 48, 16, (x, ww, hh, k) => { x.fillStyle = '#100808'; x.fillRect(0, 0, ww, hh); drawText(x, 'RISK MGMT', ww / 2, 1, 1, '#fff', 'center'); for (let i = 0; i < 10; i++) { x.fillStyle = i < k ? (k > 6 ? '#40ff60' : k > 3 ? '#ffd030' : '#ff3030') : '#302020'; x.fillRect(4 + i * 4, 10, 3, 4); } });
  scene.add(meter);
  return { scene, camera: cam, update(lt) {
    h.light(V(3, 1, 6), { warm: 0.25, win: 0 }); h.update(lt);
    const sip = 0.2 + Math.max(0, Math.sin(lt * 1.4 - 0.5)) * 0.4;
    const sway = Math.sin(lt * 1.8);
    pose(w, { ...P.idle(lt), ...P.drinkR(sip), nz: sway * 0.12 * range(lt, 1, 2), spz: sway * 0.05 });
    w.setFace(lt < 1.2 ? 'happy' : lt < 2.4 ? 'drunk' : 'bliss', lt);
    const rp = wp(w.arms[1].hand); f.g.position.set(rp.x, rp.y - 0.04, rp.z); f.liq.scale.y = Math.max(0.05, 1 - lt * 0.25);
    const lvl = Math.max(0, 10 - Math.floor(range(lt, 0.3, 3.3) * 11)); meter.userData.set(lvl);
    const hp = wp(w.head); meter.position.set(hp.x + 0.3, hp.y + 0.25, hp.z); meter.quaternion.copy(cam.quaternion); meter.visible = lt > 0.3;
    const d = V(Math.sin(0.9), 0, Math.cos(0.9));
    const k = range(lt, 0, 3.8);
    cam.position.set(hp.x + d.x * lerp(1.1, 0.55, k), hp.y - 0.05, hp.z + d.z * lerp(1.1, 0.55, k)); cam.up.set(0, 1, 0); cam.lookAt(hp.x, hp.y - 0.1, hp.z); cam.rotateZ(sway * 0.08 * k);
    if (cam.fov !== 40) { cam.fov = 40; cam.updateProjectionMatrix(); }
  } };
} };
const O1 = { start: 35.05, build() {
  const { scene, cam } = base(40);
  const wl = mesh(geo.plane(4, 3), mat(0xffffff, { map: T2.plaster(), rep: [3, 2] }), 0, 1.5, 0, scene);
  const plate = box(scene, 0.09, 0.14, 0.01, 0xf0f0e8, 0, 1.3, 0.005);
  const sw = grp(scene, 0, 1.3, 0.015); const tog = box(sw, 0.022, 0.04, 0.02, 0xe8e8e0, 0, 0, 0.01);
  const arm = armProp(scene, 0x1a1a1a === 0 ? 0 : 0xe6b08c, 0x16161c);
  return { scene, camera: cam, update(lt) {
    const on = lt > 0.35;
    setLights({ amb: on ? 0x6a4028 : 0x303844, sky: on ? 0x5a3a20 : 0x303844, dirs: [{ dir: [0.3, -0.5, -1], col: on ? 0xffa060 : 0x8090b0 }], fog: 0, fogNear: 10, fogFar: 20 });
    sw.rotation.x = on ? -0.5 : 0.5;
    const push = ss(range(lt, 0.0, 0.3)) - ss(range(lt, 0.5, 0.8));
    arm.g.position.set(0.25 - push * 0.2, lerp(0.95, 1.05, push), 0.12); arm.g.rotation.set(0, 0, 0.8);
    arm.fingers.forEach((f, i) => f.rotation.x = i === 1 ? 0 : 1.2);
    cam.position.set(0.05, 1.32, 0.45); cam.up.set(0, 1, 0); cam.lookAt(0, 1.3, 0);
  } };
} };
const O2 = { start: 35.9, build() {
  const { scene, cam, h } = hallShot({ seed: 14 });
  const sp = [speaker(h.g, -1.0, 3.3, -10.6), speaker(h.g, 1.0, 3.3, -10.6)]; sp.forEach(s2 => halo(h.g, s2.g.position.x, 3.3, -10.3, 1.2, 0x402010));
  const notes = []; for (let i = 0; i < 12; i++) notes.push(mesh(geo.plane(0.2, 0.2), mat([0xffd040, 0xff60a0, 0x60e0ff][i % 3], { map: i % 2 ? tex1.note() : tex1.note2(), unlit: true, side: THREE.DoubleSide }), 0, -9, 0, scene));
  return { scene, camera: cam, update(lt) {
    h.light(V(0, 2, -8), { warm: 1, win: 0, extra: { pos: [0, 3.0, -9.4], col: 0xffa060, range: 3.5 } }); h.update(lt);
    const beat = Math.abs(Math.sin(lt * Math.PI * 2.2)) * range(lt, 0.3, 0.4);
    sp.forEach(s => s.cones.forEach(c => c.scale.set(1 + beat * 0.3, 1, 1 + beat * 0.3)));
    notes.forEach((n, i) => { const s = sp[i % 2]; const p = ((lt - 0.35 - i * 0.1) / 1.2); if (p < 0 || p > 1) { n.visible = false; return; } n.visible = true; n.position.set(s.g.position.x + Math.sin(i * 2 + p * 3) * 0.5 * p, 3.3 - p * 0.8 + Math.sin(p * 6) * 0.1, -10.3 + p * 1.5); n.quaternion.copy(cam.quaternion); n.scale.setScalar(Math.sin(p * Math.PI)); });
    camKeys(cam, lt, [[0, [0, 2.9, -7.8], [0, 3.2, -10.6], 44], [1.2, [0, 2.9, -8.4], [0, 3.2, -10.6], 44]]);
  } };
} };
const O3 = { start: 37.1, build() {
  const { scene, cam, h } = hallShot({ seed: 15, crowd: 0.6 });
  return { scene, camera: cam, update(lt) {
    h.light(V(0, 1, 2), { warm: 1, win: 0 }); h.update(lt);
    camKeys(cam, lt, [[0, [6.5, 3.1, 8.5], [0, 1.0, 0], 50], [1.05, [6.0, 2.9, 8.0], [0, 1.0, 0], 50]]);
  } };
} };

export const SC_A = [A, B, C, D, E, F, G, H1, H2, I, J, K, L, M, N, O1, O2, O3];
