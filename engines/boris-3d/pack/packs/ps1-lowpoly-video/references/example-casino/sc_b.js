import {
  THREE, mat, mesh, grp, box, geo, newCam, camKeys, handheld, setLights, pose, mixPose, P,
  clamp, lerp, ss, smoother, range, easeOutBack, easeOutCubic, easeInCubic, pop, rng, textSign, dynSign, drawText, setCol, lerpColor, canvasTex,
} from './engine.js';
import { tex as tex1, chip, chipStack, CHIP_COLS, spritePool } from './assets.js';
import { T2, hallSet, rouletteTable2, plant2, flute, bill2, vipCard2, plateDinner, cutlery, wineGlass, luxuryBed, pendantLamp } from './assets2.js';
import { makeBoss, makeWoman, makeWaiter, makeRoller, makeHostC, P2 } from './char2.js';
import { wp, V, base, HERO, seatWoman, floaters, hallShot, officeV2 } from './sc_a.js';

function exitDoor(parent, x, z) {
  const g = grp(parent, x, 0, z); g.rotation.y = Math.PI;
  box(g, 2.2, 2.7, 0.2, 0x1a0e08, 0, 1.35, 0);
  const doors = [-1, 1].map(s => { const d = grp(g, s * 0.98, 0, 0.12); box(d, 0.95, 2.45, 0.06, 0x3a2414, -s * 0.475, 1.225, 0); box(d, 0.5, 0.9, 0.02, 0x0a0a0a, -s * 0.475, 1.6, 0.035); box(d, 0.75, 0.05, 0.08, 0xc8c8d0, -s * 0.5, 1.05, 0.07); return d; });
  const sign = mesh(geo.plane(0.7, 0.24), mat(0xffffff, { map: tex1.exit(), unlit: true, fogAmt: 0 }), 0, 2.85, 0.12, g);
  plant2(parent, x - 1.6, z - 0.4, 1.3);
  return { g, doors };
}
function goldRays(parent, col1 = 0xffb030, col2 = 0xc06010) {
  const rays = grp(parent);
  for (let i = 0; i < 18; i++) { const gg = new THREE.BufferGeometry(); gg.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0, -0.35, 5, 0, 0.35, 5, 0], 3)); gg.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 0, 0, 0, 0], 2)); gg.computeVertexNormals(); const r = mesh(gg, mat(i % 2 ? col1 : col2, { unlit: true, side: THREE.DoubleSide, fogAmt: 0 }), 0, 0, 0, rays); r.rotation.z = i / 18 * Math.PI * 2; }
  return rays;
}
function flyingChips(parent, n, seed) {
  const r = rng(seed); const out = [];
  for (let i = 0; i < n; i++) { const c = chip(CHIP_COLS[(r() * 5) | 0], 0.035, 0.008); parent.add(c); out.push({ c, a: r() * 6.28, rad: 0.35 + r() * 0.5, y: r() * 1.2 - 0.4, sp: 0.4 + r() * 0.8, rot: r() * 6 }); }
  return out;
}

const Pa = { start: 38.15, build() {
  const { scene, cam, h } = hallShot({ seed: 20, freeSeats: [17], crowd: 0.55, hideHeroDealer: true });
  const w = makeWoman(); scene.add(w.root); seatWoman(w);
  const st = [0, 1, 2].map(i => chipStack(scene, 8 - i * 2, CHIP_COLS[i], 0.45 + i * 0.1, 0.79, 0.85, 0.04, i));
  return { scene, camera: cam, update(lt) {
    h.light(V(0.5, 1, 1), { warm: 1 }); h.update(lt);
    const ang = range(lt, 1.2, 2.3);
    pose(w, { ...P2.sit(), lsx: -1.0, rsx: -1.0 + Math.sin(lt * 3) * 0.1, lex: -0.8, rex: -0.8, nx: 0.25 + ang * 0.1, spx: 0.1 });
    w.setFace(lt < 0.8 ? 'worried' : lt < 1.8 ? 'sad' : 'devastated', lt);
    st.forEach((s, i) => { const u = easeInCubic(range(lt, 0.4 + i * 0.6, 0.8 + i * 0.6)); s.position.set(0.45 + i * 0.1, 0.79, lerp(0.85, -0.3, u)); s.visible = u < 1; });
    camKeys(cam, lt, [[0, [1.2, 1.45, -0.2], [0.55, 1.15, 1.5], 42], [2.45, [0.95, 1.4, 0.2], [0.55, 1.2, 1.5], 38]]);
    handheld(cam, lt, 0.5);
  } };
} };
const Pb = { start: 40.6, whipOut: -1, build() {
  const { scene, cam, h } = hallShot({ seed: 20, freeSeats: [17], crowd: 0.55 });
  exitDoor(h.g, 4, 10.95);
  const w = makeWoman(); scene.add(w.root);
  return { scene, camera: cam, update(lt) {
    h.light(V(3, 1, 7), { warm: 1 }); h.update(lt);
    const up = range(lt, 0, 0.35), rt = Math.max(0, lt - 0.35);
    if (lt < 0.35) { seatWoman(w); pose(w, mixPose(P2.sit(), P.idle(lt), ss(up))); }
    else { const p = V(0.55 + rt * 1.1, 0, 1.6 + rt * 2.6); w.root.position.copy(p); w.root.rotation.y = 0.4; pose(w, P.run(rt, 1.5)); }
    w.setFace('shock', lt);
    const p = w.root.position;
    camKeys(cam, lt, [[0, [-1.5, 1.8, 3.8], [0.6, 1.1, 1.6], 45], [2.15, [0.2, 1.8, 7.8], [3.5, 1.2, 7.0], 48]]);
    cam.lookAt(p.x + 0.3, 1.2, p.z + 0.3);
    handheld(cam, lt, 0.9);
  } };
} };
const Q = { start: 42.75, whipIn: -1, build() {
  const { scene, cam, h } = hallShot({ seed: 21, crowd: 0.5 });
  exitDoor(h.g, 4, 10.95);
  const w = makeWoman(); scene.add(w.root);
  const b = makeBoss(); scene.add(b.root);
  const card = vipCard2(scene); card.scale.setScalar(2.2);
  const sp = spritePool(scene, 10, tex1.sparkle(), 0.06);
  return { scene, camera: cam, update(lt) {
    h.light(V(4, 1, 9), { warm: 1, extra: { pos: [4, 2.6, 10.2], col: 0x40ff70, range: 3 } }); h.update(lt);
    const stop = easeOutCubic(range(lt, 0, 0.5));
    w.root.position.set(3.4 + stop * 0.35, 0, 8.3 + stop * 1.0); w.root.rotation.y = 0.35;
    pose(w, lt < 0.5 ? P.run(lt, 1.5) : { ...P.idle(lt), spx: -0.15, lsz: -0.4, rsz: 0.4, lex: -1.0, rex: -1.0 });
    w.setFace(lt < 0.4 ? 'determined' : lt < 2.2 ? 'shock' : 'starry', lt);
    b.root.position.set(lerp(5.6, 4.35, easeOutBack(range(lt, 0.0, 0.4))), 0, 10.0); b.root.rotation.y = -2.5;
    const give = easeOutBack(range(lt, 2.0, 2.4));
    pose(b, lt < 1.6 ? { ...P.idle(lt), ...P.stopR() } : lt < 2.0 ? { ...P.idle(lt), rsx: -0.7, rex: -1.8, rsz: -0.6 } : { ...P.idle(lt), rsx: -1.3 * give, rex: -0.2, rsz: 0.05 });
    b.setFace(lt < 1.7 ? 'determined' : 'grin', lt);
    const hp = wp(b.arms[1].hand); card.position.set(hp.x, hp.y + 0.07, hp.z); card.lookAt(cam.position); card.visible = lt > 1.95;
    sp.forEach((m, i) => { const r = rng(i); const p = ((lt + r()) % 0.7) / 0.7; m.visible = lt > 2.2; m.position.set(card.position.x + (r() - 0.5) * 0.3, card.position.y + (r() - 0.5) * 0.2, card.position.z); m.quaternion.copy(cam.quaternion); m.scale.setScalar(Math.sin(p * Math.PI)); });
    camKeys(cam, lt, [[0, [6.2, 1.7, 7.6], [4.0, 1.4, 9.6], 44], [3.15, [5.7, 1.65, 8.0], [4.0, 1.45, 9.6], 38]]);
    handheld(cam, lt, 0.6);
  } };
} };
const R = { start: 45.9, build() {
  const { scene, cam } = base(32, 0x180800);
  const rays = goldRays(scene); rays.position.z = -1.5;
  const card = vipCard2(scene); card.scale.setScalar(9);
  const sp = spritePool(scene, 18, tex1.sparkle(), 0.07);
  const sheen = mesh(geo.plane(0.12, 0.9), mat(0xffffff, { unlit: true, opacity: 0.35, depthWrite: false }), 0, 0, 0.01, scene);
  return { scene, camera: cam, update(lt) {
    setLights({ amb: 0x806040, sky: 0x604020, dirs: [{ dir: [-0.3, -0.4, -1], col: 0xffe0a0 }], fog: 0x180800, fogNear: 10, fogFar: 20 });
    rays.rotation.z = lt * 0.35;
    card.position.set(0, lerp(-0.5, 0, easeOutBack(range(lt, 0, 0.5))), 0);
    card.rotation.set(-0.35 + Math.sin(lt * 1.3) * 0.08, lerp(Math.PI * 2, 0, easeOutCubic(range(lt, 0, 0.9))) + Math.sin(lt) * 0.2, -0.12);
    sheen.position.set(lerp(-0.6, 0.6, ((lt * 0.8) % 1.3) / 1.3), card.position.y, 0.05); sheen.rotation.z = 0.5; sheen.visible = Math.abs(sheen.position.x) < 0.4 && lt > 0.9;
    sp.forEach((m, i) => { const r = rng(i * 5 + 2); const p = ((lt + r() * 1.5) % 1.1) / 1.1; m.position.set((r() - 0.5) * 1.2, (r() - 0.5) * 0.8, 0.1 + r() * 0.3); m.quaternion.copy(cam.quaternion); m.scale.setScalar(Math.sin(p * Math.PI)); });
    camKeys(cam, lt, [[0, [0, 0.2, 2.2], [0, 0, 0], 32], [1.75, [0.1, 0.15, 1.8], [0, 0, 0], 32]]);
  } };
} };
const S = { start: 47.65, build() {
  const { scene, cam, h } = hallShot({ seed: 22, freeSeats: [16, 17, 18], crowd: 0.5, hideHeroDealer: true });
  const w = makeWoman(true); scene.add(w.root); seatWoman(w);
  const wt = makeWaiter(); scene.add(wt.root);
  const plate = plateDinner(scene); const glass = wineGlass(scene, 1);
  const stacks = []; for (let i = 0; i < 5; i++) stacks.push(chipStack(scene, 4 + i, CHIP_COLS[i], 0.2 + i * 0.12, 0.79, 0.95, 0.04, i));
  const conf = []; const r = rng(5); for (let i = 0; i < 60; i++) conf.push(mesh(geo.plane(0.05, 0.03), mat([0xffd040, 0xff3050, 0xffffff][i % 3], { unlit: true, side: THREE.DoubleSide }), 0, -9, 0, scene));
  const glow = spritePool(scene, 12, tex1.sparkle(), 0.06);
  return { scene, camera: cam, update(lt) {
    h.light(V(0.5, 1, 1.5), { warm: 1, extra: { pos: [0.55, 2.0, 2.0], col: 0xffd080, range: 2.2 } }); h.update(lt);
    pose(w, { ...P2.sit(), lsx: -0.9, rsx: -0.9, lex: -0.8, rex: -0.8, nx: -0.05, ny: Math.sin(lt * 0.8) * 0.15 });
    w.setFace(lt < 1.0 ? 'smile' : 'bliss', lt);
    const arrive = easeOutCubic(range(lt, 0.8, 1.8));
    wt.root.position.set(lerp(2.8, 1.5, arrive), 0, 1.3); wt.root.rotation.y = -Math.PI / 2 - 0.2;
    pose(wt, arrive < 1 ? { ...P.walk(lt, 1.0, 0.7), rsx: -1.3, rex: -0.5 } : { ...P.idle(lt), rsx: -1.2, rex: -0.5, spx: 0.15 });
    wt.setFace('smile', lt);
    const hp = wp(wt.arms[1].hand);
    const k = ss(range(lt, 1.8, 2.3));
    plate.position.lerpVectors(V(hp.x, hp.y + 0.05, hp.z), V(0.6, 0.795, 1.0), k); glass.position.set(0.85, 0.79, 0.95); glass.visible = lt > 2.3;
    conf.forEach((m, i) => { const r2 = rng(i + 3); const x = 0.55 + (r2() - 0.5) * 2.5, z = 1.3 + (r2() - 0.5) * 1.5, off = r2() * 3; const y = 3 - ((lt * 0.9 + off) % 3); m.position.set(x + Math.sin(lt * 3 + i) * 0.1, y, z); m.rotation.set(lt * 4 + i, lt * 3, i); m.visible = lt > 0.9; });
    floaters(glow, lt, 0.9, V(0.55, 1.1, 1.5), { every: 0.1, rad: 0.45, rise: 0.8, life: 1.3, cam, loop: true });
    camKeys(cam, lt, [[0, [0.55, 1.35, -0.15], [0.55, 1.2, 1.5], 44], [3.55, [0.75, 1.35, 0.35], [0.6, 1.2, 1.5], 40]]);
    handheld(cam, lt, 0.5);
  } };
} };
const Tt = { start: 51.2, build() {
  const { scene, cam } = base(40, 0x100404);
  const cl = mesh(geo.plane(3, 3), mat(0xffffff, { map: T2.tablecloth(), rep: [3, 3] }), 0, 0, 0, scene); cl.rotation.x = -Math.PI / 2;
  const p = plateDinner(scene); p.scale.setScalar(1.3);
  cutlery(scene, -0.25, 0).rotation.y = 0.05; const k = cutlery(scene, 0.25, 0.02);
  const g = wineGlass(scene, 1.2); g.position.set(0.3, 0, -0.25);
  const bot = grp(scene, -0.35, 0, -0.35); mesh(geo.cyl(0.04, 0.045, 0.28, 8), mat(0x1a0a0a), 0, 0.14, 0, bot); mesh(geo.cyl(0.015, 0.02, 0.1, 6), mat(0x1a0a0a), 0, 0.33, 0, bot); box(bot, 0.07, 0.08, 0.005, 0xe8d8a0, 0, 0.14, 0.043);
  const sal = mesh(geo.cyl(0.02, 0.02, 0.06, 6), mat(0xe8e8e8), 0.1, 0.03, -0.3, scene);
  return { scene, camera: cam, update(lt) {
    setLights({ amb: 0x604030, sky: 0x806050, dirs: [{ dir: [0.3, -1, -0.2], col: 0xffe0b0 }], pts: [{ pos: [0.3, 0.8, 0.3], col: 0xffc080, range: 1.5 }], fog: 0x100404, fogNear: 5, fogFar: 10 });
    cam.position.set(Math.sin(lt * 0.25) * 0.08, lerp(1.05, 0.85, lt / 1.7), 0.08); cam.up.set(Math.sin(lt * 0.3), 0, -Math.cos(lt * 0.3)); cam.lookAt(0, 0, 0);
  } };
} };
function suiteSet(scene) {
  const g = grp(scene);
  const fl = mesh(geo.plane(10, 8, 5, 4), mat(0xffffff, { map: tex1.planks(), rep: [5, 4] }), 0, 0, 0, g); fl.rotation.x = -Math.PI / 2;
  const rug = mesh(geo.plane(4, 3), mat(0xffffff, { map: T2.carpet(), rep: [2, 1.5] }), 0, 0.005, 0.4, g); rug.rotation.x = -Math.PI / 2;
  const vm = (w) => mat(0xffffff, { map: T2.velvet(), rep: [w, 1] });
  const w1 = mesh(geo.plane(10, 4), vm(8), 0, 2, -2.5, g);
  const w2 = mesh(geo.plane(8, 4), vm(6), -4, 2, 0, g); w2.rotation.y = Math.PI / 2;
  const w3 = mesh(geo.plane(8, 4), vm(6), 4, 2, 0, g); w3.rotation.y = -Math.PI / 2;
  const ce = mesh(geo.plane(10, 8), mat(0x2a0a0a), 0, 4, 0, g); ce.rotation.x = Math.PI / 2;
  for (let i = -4; i <= 4; i += 1) box(g, 0.08, 4, 0.06, 0xb08030, i, 2, -2.47);
  luxuryBed(g, 0, -1.2);
  const ch = pendantLamp(g, 0, 3.3, 0, { rod: 0.4 });
  setCol(ch.g.children[1].material, 0x8a1020);
  for (const x of [-3.2, 3.2]) { const fr = grp(g, x, 2.2, -2.45); box(fr, 1.0, 1.2, 0.05, 0xc89a30, 0, 0, 0); box(fr, 0.85, 1.05, 0.02, 0x3a1a20, 0, 0, 0.03); }
  plant2(g, -3.4, -1.8, 1.2);
  return g;
}
const U = { start: 52.9, build() {
  const { scene, cam } = base(48, 0x080204); suiteSet(scene);
  return { scene, camera: cam, update(lt) {
    setLights({ amb: 0x3a1a18, sky: 0x401a18, ground: 0x100404, dirs: [{ dir: [0.3, -1, -0.5], col: 0x6a3020 }], pts: [{ pos: [-1.55, 1.0, -1.9], col: 0xff8040, range: 2.5 }, { pos: [1.55, 1.0, -1.9], col: 0xff8040, range: 2.5 }, { pos: [0, 2.9, 0], col: 0xffc080, range: 4.5 }], fog: 0x080204, fogNear: 6, fogFar: 14 });
    camKeys(cam, lt, [[0, [-2.4, 1.8, 3.2], [0, 0.8, -1.2], 50], [2.05, [1.6, 1.6, 2.9], [0, 0.8, -1.2], 46]]);
  } };
} };
const Vv = { start: 54.95, build() {
  const { scene, cam, h } = hallShot({ seed: 23, freeSeats: [16, 17, 18], crowd: 0.5 });
  const w = makeWoman(true); scene.add(w.root); seatWoman(w);
  const fc = flyingChips(scene, 40, 9);
  const chk = mesh(geo.plane(0.36, 0.18), mat(0xffffff, { map: tex1.paycheck(), side: THREE.DoubleSide }), 0, 0, 0, scene);
  const poof = spritePool(scene, 14, tex1.sparkle(), 0.08);
  return { scene, camera: cam, update(lt) {
    h.light(V(0.5, 1, 1.5), { warm: 1, extra: { pos: [0.55, 2.2, 1.0], col: 0xffe0a0, range: 2.0 } }); h.update(lt);
    pose(w, { ...P2.sit(), lsx: -0.4, rsx: -0.4, lex: -0.6, rex: -0.6, lsz: -0.4, rsz: 0.4, nx: -0.15, nz: Math.sin(lt * 1.2) * 0.08 });
    w.setFace({ eyes: 'closed', brow: 0.4, mouth: 'smile', blush: 1 }, lt, { blink: false });
    const c = wp(w.head);
    fc.forEach((o, i) => { const a = o.a + lt * o.sp; o.c.position.set(c.x + Math.cos(a) * o.rad, c.y + o.y + Math.sin(lt * o.sp * 2 + i) * 0.08, c.z + Math.sin(a) * o.rad * 0.7); o.c.rotation.set(lt * 3 + o.rot, lt * 2, o.rot); o.c.visible = lt > 0.2 + i * 0.02; });
    const k = ss(range(lt, 0.8, 1.7));
    chk.position.set(lerp(c.x + 0.6, c.x, k), lerp(c.y + 0.1, c.y - 0.35, k), c.z - 0.35); chk.lookAt(cam.position); chk.rotateZ(lt * 2 * k);
    const d = range(lt, 1.65, 2.2); chk.scale.setScalar(Math.max(0.01, 1 - d)); chk.visible = d < 1;
    poof.forEach((m, i) => { const r = rng(i); const p = (lt - 1.7 - r() * 0.3) / 0.6; if (p < 0 || p > 1) { m.visible = false; return; } m.visible = true; m.position.set(c.x + (r() - 0.5) * p * 0.8, c.y - 0.35 + (r() - 0.5) * p * 0.6, c.z - 0.3); m.quaternion.copy(cam.quaternion); m.scale.setScalar(1 - p); });
    camKeys(cam, lt, [[0, [0.55, 1.4, 0.3], [0.55, 1.2, 1.5], 44], [3.5, [0.55, 1.34, 0.7], [0.55, 1.22, 1.5], 38]]);
    handheld(cam, lt, 0.4);
    return { blur: 3, shutter: 0.04 };
  } };
} };
const W = { start: 58.45, build() {
  const { scene, cam, h } = hallShot({ seed: 23, freeSeats: [16, 17, 18], crowd: 0.5 });
  const w = makeWoman(true); scene.add(w.root); seatWoman(w);
  const card = vipCard2(scene); card.scale.setScalar(2.4);
  const pts = dynSign(0.4, 0.13, 64, 20, (x, ww, hh, k) => { x.fillStyle = '#1a1000'; x.fillRect(0, 0, ww, hh); x.fillStyle = '#ffd040'; x.fillRect(0, 0, ww, 1); x.fillRect(0, hh - 1, ww, 1); drawText(x, 'LOYALTY PTS', ww / 2, 2, 1, '#ffd040', 'center'); drawText(x, k, ww / 2, 11, 1, '#fff', 'center'); });
  scene.add(pts);
  const flip = dynSign(0.34, 0.1, 48, 14, (x, ww, hh, k) => { x.fillStyle = k ? '#003010' : '#300000'; x.fillRect(0, 0, ww, hh); drawText(x, k ? 'EARNING' : 'LOSING', ww / 2, 4, 1, k ? '#40ff70' : '#ff3030', 'center'); });
  scene.add(flip);
  const sp = spritePool(scene, 14, tex1.sparkle(), 0.05);
  return { scene, camera: cam, update(lt) {
    h.light(V(0.5, 1, 1.5), { warm: 1, extra: { pos: [0.55, 1.6, 0.9], col: 0xffd090, range: 1.6 } }); h.update(lt);
    pose(w, { ...P2.sit(), lsx: -1.3, rsx: -1.3, lex: -0.9, rex: -0.9, lsz: 0.15, rsz: -0.15, nx: 0.05 });
    w.setFace(lt < 1.5 ? 'smile' : lt < 2.3 ? 'shock' : 'starry', lt);
    const l = wp(w.arms[0].hand), r = wp(w.arms[1].hand);
    card.position.set((l.x + r.x) / 2, (l.y + r.y) / 2 + 0.05, (l.z + r.z) / 2 - 0.03); card.lookAt(cam.position); card.rotateX(-0.2);
    const hp = wp(w.head);
    flip.userData.set(lt > 1.65 ? 1 : 0); flip.position.set(hp.x + 0.3, hp.y + 0.12, hp.z - 0.2); flip.quaternion.copy(cam.quaternion); flip.rotateX(lt > 1.5 && lt < 1.8 ? Math.sin((lt - 1.5) / 0.3 * Math.PI) * 1.4 : 0); flip.visible = lt > 0.8 && lt < 2.3;
    const n = Math.round(12500 * easeOutCubic(range(lt, 2.25, 3.9)) / 10) * 10;
    pts.userData.set('+' + n.toLocaleString('en-US')); pts.position.set(hp.x - 0.3, hp.y + 0.02, hp.z - 0.2); pts.quaternion.copy(cam.quaternion); pts.visible = lt > 2.2; pts.scale.setScalar(Math.max(0.01, pop(lt, 2.2)));
    floaters(sp, lt, 2.3, V(hp.x - 0.3, hp.y + 0.05, hp.z - 0.2), { every: 0.08, rad: 0.18, rise: 0.4, life: 0.8, cam, loop: true });
    camKeys(cam, lt, [[0, [0.55, 1.36, 0.25], [0.55, 1.28, 1.5], 42], [4.05, [0.55, 1.34, 0.5], [0.55, 1.28, 1.5], 40]]);
    handheld(cam, lt, 0.6);
  } };
} };
// high roller at hero table
const X = { start: 62.5, build() {
  const { scene, cam, h } = hallShot({ seed: 24, freeSeats: [16, 17, 18], crowd: 0.5 });
  const hr = makeRoller(); scene.add(hr.root); seatWoman(hr);
  const chips = []; const r = rng(3);
  for (let s = 0; s < 8; s++) { const st = chipStack(scene, 14 + (r() * 8 | 0), CHIP_COLS[[3, 0, 5, 1][s % 4]], 1.0 + (s % 4) * 0.12, 0.79, 0.75 + Math.floor(s / 4) * 0.1, 0.04, s); chips.push({ st, x0: st.position.x, z0: st.position.z, d: r() * 0.2 }); }
  const loss = textSign('-$100,000', { px: 2, color: '#ff3030', outline: '#000000', h: 0.14 }); scene.add(loss);
  return { scene, camera: cam, update(lt) {
    h.light(V(0.5, 1, 1.5), { warm: 1 }); h.update(lt);
    pose(hr, lt < 1.8 ? { ...P2.sit(), ...P.rub(lt), hy: -0.42 } : { ...P2.sit(), lsx: -1.2, rsx: -1.2, lex: -1.7, rex: -1.7, lsz: 0.3, rsz: -0.3 });
    hr.setFace(lt < 0.2 ? 'grin' : lt < 1.8 ? 'dollar' : lt < 2.5 ? 'shock' : 'devastated', lt);
    chips.forEach(c => { const u = easeInCubic(range(lt, 1.85 + c.d, 2.5 + c.d)); c.st.position.set(c.x0, 0.79, lerp(c.z0, -0.4, u)); c.st.rotation.z = Math.sin(u * 3) * 0.2 * (1 - u); c.st.visible = u < 0.98; });
    loss.visible = lt > 2.55; loss.scale.setScalar(Math.max(0.01, pop(lt, 2.55))); loss.position.set(0.55, 1.95 + range(lt, 2.55, 3.3) * 0.1, 1.2); loss.quaternion.copy(cam.quaternion);
    const xr = { blur: lt > 1.85 && lt < 2.7 ? 4 : 1, shutter: 0.06 };
    camKeys(cam, lt, [[0, [0.3, 1.6, -0.9], [0.55, 1.1, 1.3], 55], [0.3, [0.35, 1.55, -0.6], [0.55, 1.15, 1.3], 40], [3.3, [0.5, 1.4, 0.1], [0.55, 1.3, 1.5], 38]], { ease: (u) => u < 1 ? smoother(u) : 1 });
    handheld(cam, lt, 0.6);
    return xr;
  } };
} };
const Y = { start: 65.8, build() {
  const { scene, cam, h } = hallShot({ seed: 24, freeSeats: [16, 17, 18], crowd: 0.5 });
  const hr = makeRoller(); scene.add(hr.root); seatWoman(hr);
  return { scene, camera: cam, update(lt) {
    h.light(V(0.5, 1, 1.5), { warm: 0.7, extra: { pos: [0.55, 1.4, 0.6], col: 0x6070a0, range: 1.8 } }); h.update(lt);
    const sl = ss(range(lt, 0, 0.4));
    pose(hr, { ...P2.sit(), spx: 0.75 * sl, nx: 0.5 * sl, nz: 0.4 * sl, lsx: -1.3, rsx: -1.3, lex: -1.2, rex: -1.2, lsz: -0.3, rsz: 0.5 });
    hr.setFace('devastated', lt);
    camKeys(cam, lt, [[0, [-0.4, 1.05, 0.75], [0.55, 0.95, 1.1], 46], [1.55, [-0.3, 1.0, 0.8], [0.55, 0.95, 1.15], 42]]);
    handheld(cam, lt, 0.5);
  } };
} };
const Z = { start: 67.35, build() {
  const { scene, cam, h } = hallShot({ seed: 24, freeSeats: [16, 17, 18], crowd: 0.5, hideHeroDealer: true });
  const hr = makeRoller(); scene.add(hr.root); seatWoman(hr);
  const b = makeBoss(); scene.add(b.root);
  const ho = makeHostC(); scene.add(ho.root);
  return { scene, camera: cam, update(lt) {
    h.light(V(0.5, 1, 1.8), { warm: 0.9 }); h.update(lt);
    pose(hr, { ...P2.sit(), spx: 0.75, nx: 0.5, nz: 0.4, lsx: -1.3, rsx: -1.3, lex: -1.2, rex: -1.2, lsz: -0.3, rsz: 0.5 });
    hr.setFace('devastated', lt);
    b.root.position.set(lerp(-0.8, -0.35, easeOutCubic(range(lt, 0, 0.8))), 0, 1.95); b.root.rotation.y = 2.0;
    pose(b, lt < 0.8 ? P.walk(lt, 1, 0.6) : { ...P.idle(lt), ...P.pointR(), rsx: -1.1, rsz: 0.5 });
    b.setFace(lt < 1.5 ? 'smile' : 'grin', lt);
    const ha = easeOutCubic(range(lt, 2.1, 3.1));
    ho.root.position.set(lerp(3.0, 1.35, ha), 0, lerp(3.5, 2.05, ha)); ho.root.rotation.y = lerp(-2.3, -2.0, ha);
    pose(ho, ha < 1 ? P.walk(lt, 1.0, 0.8) : { ...P.idle(lt), spx: 0.25, nx: 0.2, rsx: -0.6, rsz: 0.3 });
    ho.setFace('warm', lt);
    camKeys(cam, lt, [[0, [0.6, 1.55, -0.6], [0.5, 1.2, 1.8], 46], [3.45, [0.6, 1.5, -0.2], [0.5, 1.25, 1.8], 42]]);
    handheld(cam, lt, 0.5);
  } };
} };
const U2 = { start: 70.8, build() {
  const { scene, cam } = base(48, 0x080204); suiteSet(scene);
  const sp = spritePool(scene, 14, tex1.sparkle(), 0.12);
  return { scene, camera: cam, update(lt) {
    setLights({ amb: 0x4a2018, sky: 0x401a18, ground: 0x100404, dirs: [{ dir: [0.3, -1, -0.5], col: 0x7a3a20 }], pts: [{ pos: [-1.55, 1.0, -1.9], col: 0xff8040, range: 2.5 }, { pos: [1.55, 1.0, -1.9], col: 0xff8040, range: 2.5 }, { pos: [0, 2.9, 0], col: 0xffd090, range: 5 }], fog: 0x080204, fogNear: 6, fogFar: 14 });
    floaters(sp, lt, 0, V(0, 0.8, -1.2), { every: 0.06, rad: 1.3, rise: 1.2, life: 1.0, cam, loop: true });
    camKeys(cam, lt, [[0, [0.3, 2.8, 3.6], [0, 0.6, -1.2], 46], [1.0, [0, 2.2, 3.0], [0, 0.7, -1.2], 44]]);
  } };
} };
const AA = { start: 71.8, build() {
  const { scene, cam, h } = hallShot({ seed: 24, freeSeats: [16, 17, 18], crowd: 0.5 });
  h.dealers.forEach(d => { if (Math.abs(d.root.position.x - 0.8) < 0.2 && Math.abs(d.root.position.z + 0.45) < 0.2) d.root.visible = false; });
  const hr = makeRoller(); scene.add(hr.root); seatWoman(hr);
  const ho = makeHostC(); scene.add(ho.root); ho.root.position.set(0.9, 0, -0.35); ho.root.rotation.y = 0.2;
  const r = rng(8); for (let i = 0; i < 14; i++) chipStack(scene, 12 + (r() * 10 | 0), CHIP_COLS[[1, 0, 3][i % 3]], -0.1 + (i % 7) * 0.13, 0.79, 0.05 + Math.floor(i / 7) * 0.12, 0.04, i);
  const tiny = chipStack(scene, 2, CHIP_COLS[0], 0, 0, 0, 0.04, 50);
  const lbl = textSign('YOUR SHARE: 1%', { px: 1, bg: '#003010', color: '#60ff80', border: '#60ff80', h: 0.06 }); scene.add(lbl);
  return { scene, camera: cam, update(lt) {
    h.light(V(0.5, 1, 1), { warm: 1 }); h.update(lt);
    const push = ss(range(lt, 0.3, 1.2));
    pose(ho, { ...P.idle(lt), rsx: -1.1 * (0.5 + push * 0.5), rex: -0.3, spx: 0.2 * push });
    ho.setFace('warm', lt);
    tiny.position.set(0.6, 0.79, lerp(0.35, 1.0, push));
    pose(hr, { ...P2.sit(), spx: lerp(0.5, 0.1, push), nx: lerp(0.4, 0.3, push), lsx: -1.1, rsx: -1.1, lex: -0.9, rex: -0.9 });
    hr.setFace(lt < 1.2 ? 'sad' : lt < 1.8 ? 'shock' : 'smile', lt);
    lbl.visible = lt > 1.2; lbl.scale.setScalar(Math.max(0.01, pop(lt, 1.2))); lbl.position.set(0.6, 0.93, 1.0); lbl.quaternion.copy(cam.quaternion);
    camKeys(cam, lt, [[0, [1.8, 1.6, -0.3], [0.5, 0.95, 0.8], 44], [1.15, [1.2, 1.25, 0.3], [0.6, 0.85, 0.9], 36], [2.55, [1.3, 1.35, 0.1], [0.55, 1.0, 1.2], 40]]);
    handheld(cam, lt, 0.5);
  } };
} };
const AB = { start: 74.35, build() {
  const { scene, cam, h } = hallShot({ seed: 25, freeSeats: [16, 17, 18], crowd: 0.5 });
  const hr = makeRoller(); scene.add(hr.root); seatWoman(hr);
  const ho = makeHostC(); scene.add(ho.root); ho.root.position.set(0.95, 0, 1.75); ho.root.rotation.y = -2.2;
  const heart = mesh(geo.plane(0.2, 0.2), mat(0xffffff, { map: tex1.heart(), unlit: true, side: THREE.DoubleSide }), 0, 0, 0, scene);
  return { scene, camera: cam, update(lt) {
    h.light(V(0.5, 1, 1), { warm: 1, extra: { pos: [0.5, 1.7, 0.6], col: 0xffb070, range: 1.7 } }); h.update(lt);
    const sob = Math.sin(lt * 9) * 0.03;
    pose(hr, { ...P2.sit(), spx: 0.15 + sob, nx: 0.1 + sob, lsx: -0.9, rsx: -0.9, lex: -0.9, rex: -0.9 });
    hr.setFace({ eyes: 'happy', brow: 1.1, mouth: 'smile', tears: 1 }, lt);
    pose(ho, { ...P.idle(lt), spx: 0.3, nx: 0.2, lsx: -1.3, lsz: 0.2, lex: -0.4 + Math.sin(lt * 5) * 0.08 });
    ho.setFace('warm', lt);
    const hp = wp(hr.head);
    heart.visible = lt > 0.75; heart.scale.setScalar(Math.max(0.01, pop(lt, 0.75)) * (1 + Math.sin(lt * 7) * 0.06)); heart.position.set(hp.x - 0.25, hp.y + 0.28, hp.z - 0.1); heart.quaternion.copy(cam.quaternion);
    camKeys(cam, lt, [[0, [0.35, 1.3, 0.6], [0.6, 1.25, 1.55], 38], [2.9, [0.4, 1.28, 0.85], [0.6, 1.25, 1.55], 36]]);
    handheld(cam, lt, 0.5);
  } };
} };
const AC = { start: 77.25, whipOut: 1, build() {
  const { scene, cam } = base(30, 0x040404);
  const back = mesh(geo.plane(8, 5), mat(0xffffff, { map: T2.panelWood(), rep: [6, 2] }), 0, 1.6, -1.8, scene);
  const b = makeBoss(); scene.add(b.root); b.root.position.set(0, 0, 0);
  const nums = []; const r = rng(2); const words = ['$500', 'LOSS $100K', '0.5%', '98% RETURN', 'GIFT = MIN', 'x 0.005', 'KEEP PLAYING'];
  for (let i = 0; i < 7; i++) { const t = textSign(words[i], { px: 1, color: '#40ff70', h: 0.035 }); scene.add(t); nums.push({ t, x: (r() - 0.5) * 0.6, y: 1.5 + r() * 0.35, z: 0.1 + r() * 0.15, d: 1.0 + i * 0.35 }); }
  return { scene, camera: cam, update(lt) {
    setLights({ amb: 0x181414, sky: 0x201818, ground: 0x080404, dirs: [{ dir: [0.6, -0.3, -1], col: 0xb09080 }, { dir: [-0.8, 0, -0.3], col: 0x203040 }], pts: [{ pos: [0, 1.4, 0.8], col: 0x205030, range: 1.4 }], fog: 0x040404, fogNear: 3, fogFar: 6 });
    pose(b, { ...P.idle(lt), nx: -0.05, ny: Math.sin(lt * 0.5) * 0.08 });
    b.setFace(lt < 1.5 ? 'smug' : lt < 3.4 ? 'evil' : 'grin', lt);
    nums.forEach(n => { n.t.visible = lt > n.d; n.t.position.set(n.x, n.y + (lt - n.d) * 0.03, n.z); n.t.quaternion.copy(cam.quaternion); n.t.scale.setScalar(Math.max(0.01, pop(lt, n.d))); });
    camKeys(cam, lt, [[0, [0.05, 1.66, 1.4], [0, 1.64, 0], 30], [4.5, [0.02, 1.66, 0.85], [0, 1.65, 0], 30]]);
    handheld(cam, lt, 0.4);
  } };
} };
const AD = { start: 81.75, whipIn: 1, build() {
  const { scene, cam, h } = hallShot({ seed: 30, crowd: 0.85 });
  const sp = spritePool(scene, 20, tex1.sparkle(), 0.15);
  return { scene, camera: cam, update(lt) {
    h.light(V(0, 1, 2), { warm: 1, nLamps: 6 }); h.update(lt);
    floaters(sp, lt, 1.5, V(0.5, 2.0, 0.5), { every: 0.05, rad: 5, rise: 1.2, life: 1.2, cam, loop: true });
    camKeys(cam, lt, [[0, [-5.5, 1.5, 9.5], [0, 1.2, 0], 52], [2.65, [-3.5, 3.4, 8.5], [0.5, 0.8, 0], 52]]);
  } };
} };
const AE = { start: 84.4, build() {
  const { scene, cam, h } = hallShot({ seed: 31, crowd: 0.85 });
  return { scene, camera: cam, update(lt) {
    h.light(V(lerp(-5, 5, lt / 2.15), 1, 3), { warm: 1, nLamps: 6 }); h.update(lt);
    camKeys(cam, lt, [[0, [-6, 1.9, 3.2], [-4, 1.0, 0], 44], [2.15, [3.5, 1.9, 3.2], [5.5, 1.0, 0], 44]], { ease: (u) => u });
  } };
} };
const AF = { start: 86.55, build() {
  const { scene, cam, h } = hallShot({ seed: 32, crowd: 0.8, freeSeats: [17] });
  const b = makeBoss(); scene.add(b.root); b.root.position.set(-1.5, 0, 4.2); b.root.rotation.y = Math.PI - 0.3;
  const w = makeWoman(true); scene.add(w.root); seatWoman(w);
  const fc = flyingChips(scene, 16, 4);
  return { scene, camera: cam, update(lt) {
    h.light(V(0, 1, 2), { warm: 1, nLamps: 6 }); h.update(lt);
    pose(b, { ...P.idle(lt), lsx: 0.2, rsx: 0.2, lsz: 0.25, rsz: -0.25, lex: -0.3, rex: -0.3 }); b.setFace('smug', lt);
    pose(w, { ...P2.sit(), lsx: -1.0, rsx: -1.0 - Math.max(0, Math.sin(lt * 4)) * 0.3, lex: -0.7, rex: -0.7 }); w.setFace('bliss', lt);
    fc.forEach((o, i) => { const p = ((lt * 0.8 + i / 16) % 1); o.c.position.set(0.55 + (i % 4 - 1.5) * 0.08, 0.8 + Math.sin(p * Math.PI) * 0.25, lerp(1.1, 0.0, p)); o.c.rotation.set(p * 8, i, 0); });
    const hp = wp(b.head);
    cam.position.set(hp.x - 0.35, hp.y + 0.12, hp.z + 0.65 + lt * 0.15); cam.up.set(0, 1, 0); cam.lookAt(0.55, 1.0, 1.4);
    if (cam.fov !== 42) { cam.fov = 42; cam.updateProjectionMatrix(); }
  } };
} };

export const SC_B = [Pa, Pb, Q, R, S, Tt, U, Vv, W, X, Y, Z, U2, AA, AB, AC, AD, AE, AF];
