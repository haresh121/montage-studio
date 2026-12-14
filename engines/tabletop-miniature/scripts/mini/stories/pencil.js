// Example story: "How a pencil is made" - a toy pencil factory on a wooden desk, one shot per script line.
// Copy the STRUCTURE (exports, shots with area/update/camera/subjects); invent your own sets every time.
// script.txt:
//   Every pencil starts as two powders: *graphite* and clay.
//   Mixed with water, the paste is squeezed into thin *rods*, then baked at about a thousand degrees.
//   Meanwhile, a block of *cedar* is sliced into slats, and each slat gets eight grooves.
//   A rod drops into every groove, and a second slat is glued on top, like a *sandwich*.
//   The sandwich is cut into eight pencils, and each one gets a coat of *paint*.
//   About fourteen billion are made every year. This one is *yours*.
import * as THREE from 'three';

export const STAGE = { bg: 0xf4e7d3, table: '#b98352' };
export const CAPTION_STYLE = 'sticker';
export const ACCENT = [255, 92, 56];
export const MUSIC = 'playful toy-box pop, plucky marimba, glockenspiel, light claps, bouncy 110 bpm, cheerful, no vocals';

export function build(K, scene, lines, T) {
  const { v3, lerp, ease, easeOut } = K;
  const crew = []; // [worker, mode]
  const addWorker = (seed, x, z, ry, mode, opt) => { const w = K.worker(seed, opt); w.position.set(x, 0, z); w.rotation.y = ry; scene.add(w); crew.push([w, mode]); return w; };
  const tick = [];
  const scenery = (cx, seed) => { const r = K.rand(seed); for (let i = 0; i < 7; i++) { const t = K.tree(seed + i, 0.8 + r() * 0.6); t.position.set(cx - 30 + r() * 60, 0, -14 - r() * 12); scene.add(t); } };

  // ---- shot 1: two powder mounds and a shovel crew
  const A = 0;
  const graphite = K.mound(0x3b3e45, 6, 3.4, 1); graphite.position.set(A - 5, 0, 0); graphite.material = K.toy(0x3b3e45, 0.55, { metalness: 0.35, clearcoat: 0 }); scene.add(graphite);
  const clay = K.mound(0xd9c29b, 5.5, 3, 2); clay.position.set(A + 6.5, 0, 1); scene.add(clay);
  const f1 = K.building(9, 6, 7, 0xe8e2d6, 0x3e6fb0); f1.position.set(A + 2, 0, -14); scene.add(f1);
  [[-11, 4, 0.8], [-1, 6, -0.4], [1.5, 5.5, 0.5], [12, 4.5, -0.9], [4, 8, 0.1]].forEach(([x, z, ry], i) => addWorker(10 + i, A + x, z, ry, 'work'));
  scenery(A, 3);

  // ---- shot 2: mixer drum -> extruder squeezing a rod -> kiln
  const B = 80;
  const drum = K.cyl(2.3, 5, 0x8d99a8); drum.rotation.z = Math.PI / 2; drum.position.set(B - 9, 4.2, 0); scene.add(drum);
  for (let i = 0; i < 4; i++) { const s = K.box(5.2, 0.25, 0.4, 0xd9534f); s.position.set(0, 2.3, 0); const piv = new THREE.Group(); piv.rotation.x = i * Math.PI / 2; piv.add(s); s.position.y = 2.2; drum.add(piv); piv.rotation.z = -Math.PI / 2; }
  const base = K.box(5, 2, 4, 0x5b6573); base.position.set(B - 9, 0, 0); scene.add(base);
  const ext = K.box(4, 3, 3, 0xf0b429); ext.position.set(B - 2, 0, 0); scene.add(ext);
  const rod = K.cyl(0.28, 1, 0x1f2024, 16, 0.35); rod.rotation.z = Math.PI / 2; rod.position.set(B + 0.5, 1.6, 0); scene.add(rod);
  const tray = K.box(8, 0.5, 4, 0x6d4c35); tray.position.set(B + 6, 0, 4.5); scene.add(tray);
  for (let i = 0; i < 9; i++) { const r = K.cyl(0.2, 7, 0x1f2024, 12, 0.35); r.rotation.z = Math.PI / 2; r.position.set(B + 6, 0.72, 3 + i * 0.36); scene.add(r); }
  const kl = K.kiln(); kl.position.set(B + 13, 0, -1); scene.add(kl);
  const sm = K.smoke(7, 4); sm.position.set(B + 15.5, 10.5, -2.5); scene.add(sm); tick.push((t) => sm.userData.tick(t));
  [[-14, 4, 0.6, 'work'], [0, 7, -0.3, 'walk'], [11, 8.5, 0.2, 'work']].forEach(([x, z, ry, m], i) => addWorker(20 + i, B + x, z, ry, m));
  scenery(B, 5);

  // ---- shot 3: a cedar block, slats, and a grooving machine on a conveyor
  const C = 160;
  const cedar = K.mesh(new THREE.BoxGeometry(10, 5, 6), new THREE.MeshStandardMaterial({ map: K.woodTex('#d08a52', 11), roughness: 0.7 })); cedar.position.set(C - 14, 2.5, -2); scene.add(cedar);
  for (let i = 0; i < 6; i++) { const s = K.slat(10, 4, 0.5, 0); s.position.set(C - 14, i * 0.52, 4.5); s.rotation.y = 0.05 * i; scene.add(s); }
  const belt = K.conveyor(26, 4.4); belt.position.set(C + 4, 0, 0); scene.add(belt); tick.push((t) => belt.userData.tick(t, 2));
  const house = K.box(5, 4.6, 6, 0x2f7d6b); house.position.set(C + 4, 0, 0); scene.add(house);
  const blade = K.cyl(1.8, 0.15, 0xd8dde3, 32, 0.2); blade.material = K.toy(0xd8dde3, 0.2, { metalness: 0.9 }); blade.rotation.x = Math.PI / 2; blade.position.set(C + 4, 5.4, 0); scene.add(blade);
  const plain = K.slat(9, 4, 0.5, 0); scene.add(plain); const grooved = K.slat(9, 4, 0.5, 8); scene.add(grooved);
  [[-8, 6, 0.7, 'walk'], [11, 5, -0.6, 'work']].forEach(([x, z, ry, m], i) => addWorker(30 + i, C + x, z, ry, m));
  scenery(C, 7);

  // ---- shot 4: rods drop into the grooves, the top slat closes the sandwich
  const D = 240;
  const bottom = K.slat(12, 4, 0.5, 8); bottom.position.set(D, 0, 0); scene.add(bottom);
  const rods = []; for (let i = 0; i < 8; i++) { const r = K.cyl(0.17, 12, 0x1f2024, 12, 0.35); r.rotation.z = Math.PI / 2; scene.add(r); rods.push(r); }
  const top = K.slat(12, 4, 0.5, 8); top.rotation.x = Math.PI; scene.add(top);
  const glue = K.cyl(0.35, 1.6, 0xfafafa); glue.position.set(D - 7.5, 1.6, 3); scene.add(glue);
  [[-8, 3, 0.9, 'work'], [7.5, 4, -0.8, 'idle'], [3, 6, 0.1, 'idle']].forEach(([x, z, ry, m], i) => addWorker(40 + i, D + x, z, ry, m));
  scenery(D, 9);

  // ---- shot 5: the sandwich is cut into 8 sticks that pass through a paint arch
  const E = 320;
  const cutter = K.box(4, 4, 8, 0x7a52d1); cutter.position.set(E - 8, 0, 0); scene.add(cutter);
  const arch = new THREE.Group(); for (const z of [-5, 5]) { const p = K.box(0.8, 6, 0.8, 0x2f6fde); p.position.set(0, 0, z); arch.add(p); } const beam = K.box(0.8, 0.8, 10.8, 0x2f6fde); beam.position.y = 6; arch.add(beam); arch.position.set(E + 3, 0, 0); scene.add(arch);
  const mist = K.smoke(5, 9); mist.children.forEach((p) => (p.material = new THREE.MeshStandardMaterial({ color: 0xffe066, transparent: true, opacity: 0.5, roughness: 1 }))); mist.position.set(E + 3, 0.5, 0); mist.scale.set(0.5, 0.35, 0.5); scene.add(mist); tick.push((t) => mist.userData.tick(t * 2));
  const sticks = []; for (let i = 0; i < 8; i++) { const p = K.pencil(9, 0.45, 0xd9a066, { eraser: false }); p.userData.body.material = K.toy(0xd9a066, 0.5).clone(); scene.add(p); sticks.push(p); }
  [[-6, 7, 0.5, 'idle'], [12, 6, -0.7, 'work']].forEach(([x, z, ry, m], i) => addWorker(50 + i, E + x, z, ry, m));
  scenery(E, 11);

  // ---- shot 6: a real-size pencil lies across the toy town; a giant hand picks it up
  const F = 420;
  const big = K.pencil(56, 3.1, 0xf5c400); big.position.set(F, 3.1, 2); big.rotation.y = 0.55; scene.add(big);
  [[-26, -12, 0xe8e2d6], [-12, -16, 0xf2d0a4], [10, -15, 0xd6e4f0], [26, -11, 0xf0c8c8]].forEach(([x, z, c], i) => { const b = K.building(7, 5 + i, 6, c, [0x3e6fb0, 0x8a3b2e, 0x2f7d6b, 0x7a52d1][i]); b.position.set(F + x, 0, z); scene.add(b); });
  for (let i = 0; i < 9; i++) addWorker(60 + i, F - 16 + i * 4, 12 + (i % 2) * 2.5, Math.PI + (i - 4) * 0.08, 'cheer');
  const hnd = K.hand(); hnd.rotation.y = Math.PI / 2 + 0.55; hnd.scale.setScalar(2); scene.add(hnd);
  scenery(F, 13);

  const cam = (tg, d, e, az) => ({ pos: K.orbit(tg, d, e, az), look: v3(...tg), band: 0.1 });
  const s1 = Array.from({ length: 8 }, (_, i) => -1.75 + i * 0.5);
  return {
    update(t) {
      tick.forEach((f) => f(t));
      for (const [w, m] of crew) K.animWorker(w, t, { walk: m === 'walk' ? 1 : 0, work: m === 'work' ? 1 : 0, cheer: m === 'cheer' ? 1 : 0 });
      drum.rotation.x = t * 1.6; blade.rotation.y = t * 12;
    },
    shots: [
      { line: 0, area: A, subjects: () => [graphite, clay],
        camera: (t, u) => cam([A + 0.5, 1.5, 1], lerp(62, 44, ease(u)), lerp(50, 38, ease(u)), lerp(-8, 6, ease(u))) },

      { line: 1, area: B, subjects: () => [ext, rod, kl],
        update: (t, u) => { const L = 0.5 + easeOut(u * 1.3) * 11; rod.scale.set(1, L, 1); rod.position.x = B + L / 2; kl.userData.door.material.emissiveIntensity = 1.8 + 0.6 * Math.sin(t * 5); },
        camera: (t, u) => cam([B + 2 + 4 * ease(u), 2.5, 0.5], 58, 36, lerp(-28, -6, ease(u))) },

      { line: 2, area: C, subjects: () => [house, plain, grooved],
        update: (t, u) => { plain.position.set(C - 6 + 9.5 * Math.min(1, u * 1.6), 1.22, 0); grooved.position.set(C + 4 + Math.max(0, u * 1.6 - 0.6) * 9, 1.22, 0); grooved.visible = u > 0.38; },
        camera: (t, u) => cam([C + 1, 1.5, 0], lerp(56, 42, ease(u)), 40, lerp(12, 0, ease(u))) },

      { line: 3, area: D, subjects: () => [bottom, top],
        update: (t, u) => {
          rods.forEach((r, i) => { const a = 0.04 + i * 0.055, k = easeOut((u - a) / 0.1); r.position.set(D, lerp(7, 0.5, k) + (k >= 1 ? 0 : 0), s1[i]); r.visible = u > a - 0.02; });
          const k = ease((u - 0.6) / 0.25); top.position.set(D, lerp(9, 1.0, k), 0);
        },
        camera: (t, u) => cam([D, 0.6, 0], lerp(36, 27, ease(u)), lerp(66, 46, ease(u)), lerp(20, 34, ease(u))) },

      { line: 4, area: E, subjects: () => sticks,
        update: (t, u) => sticks.forEach((p, i) => {
          const x = E - 5 + u * 20 - i * 0.12, spread = Math.min(1, Math.max(0, (x - (E - 6)) / 6));
          p.position.set(x, 0.45, (i - 3.5) * (0.95 + spread * 0.5)); p.rotation.x = Math.PI / 6;
          const paint = Math.min(1, Math.max(0, (x - (E + 2)) / 2.5)); p.userData.body.material.color.setHex(0xd9a066).lerp(new THREE.Color(0xf5c400), paint);
        }),
        camera: (t, u) => cam([E + 3, 0.8, 0], 40, 36, lerp(-40, 18, ease(u))) },

      { line: 5, area: F, subjects: (t, u) => (u > 0.5 ? [big, hnd] : [big]),
        update: (t, u) => { const d = ease((u - 0.5) / 0.28), g = ease((u - 0.78) / 0.12), lift = ease((u - 0.88) / 0.12);
          hnd.position.set(F + 2, lerp(80, 11.5, d) + lift * 3, 2.3); hnd.userData.curl(g); big.position.y = 3.1 + lift * 3; hnd.visible = u > 0.45; },
        camera: (t, u) => cam([F, lerp(3, 7, ease(u)), 0], lerp(58, 105, ease(u)), lerp(28, 42, ease(u)), lerp(4, -6, ease(u))) },
    ],
  };
}
