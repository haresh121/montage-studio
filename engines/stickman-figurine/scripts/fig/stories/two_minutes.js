// Example story: "The two-minute trick" - mindset lesson, glossy toy stickman in a studio cyc.
// Copy the STRUCTURE (constants, build -> update, shots, cast); invent new sets and stories every time.
// script.txt (rows starting NAME: are character lines -> speech bubbles; others are narration):
//   This is Sam. Sam has one *huge* task, and he keeps avoiding it.
//   Every time he looks at it, it feels *heavier*.
//   SAM: I'll start tomorrow.
//   So here's a trick: promise yourself just *two* minutes. Nothing more.
//   Two minutes is too small to fear, so you actually *begin*.
//   And once you've begun, the rest feels far more *possible*.
//   SAM: Okay. Maybe ten more minutes.
// Sculta props: put models/<name>.sculta next to story.js, build with engines/sculta/build.py PROJECT_DIR, then
//   const mug = await K.glb('assets/models/mug.glb', { height: 3 });   (make build async: export async function build)
export const LOOK = 'glossy';          // glossy | wood | flat | clay  (clay -> STEP = 12)
export const STEP = 0;
export const STAGE = { bg: 0xece7df, table: null };
export const CAPTION_STYLE = 'punch';
export const ACCENT = [255, 196, 0];
export const MUSIC = 'light lo-fi beat, soft electric piano, warm bass, gentle 85 bpm, thoughtful and hopeful, no vocals';

export function build(K, F, scene, lines, T, talk) {
  const { v3, lerp, ease } = K;
  F.cyc(scene, 0xece7df);
  const sam = F.figure(LOOK, 'stick', {}, { seed: 3 }); F.place(sam, -4, 0, 2, 20); scene.add(sam);
  const task = F.block(8, 8, 8, 0x8c93a3, 0.6); task.position.set(5, 0, -2); scene.add(task);
  const seat = F.block(4, 3, 4, 0xe0a458, 0.5); seat.position.set(-18, 0, 4); scene.add(seat);
  const clk = F.clock(10, 15, -8, 2.8); scene.add(clk);
  const bits = Array.from({ length: 8 }, () => { const b = F.block(3.2, 3.2, 3.2, 0x8c93a3, 0.6); scene.add(b); return b; });
  const cam = (tg, d, e, az, k = {}) => ({ pos: K.orbit(tg, d, e, az), look: v3(...tg), ...k });

  // Every shot's update runs every frame (u clamped to 0..1), so set state both ways - frames render in any order.
  const s1 = (t, u) => { F.place(sam, -4 - 3 * ease(u), 0, 2, lerp(20, -40, ease(u))); F.pose(sam, F.mixpose('stand', 'shrug', u * 2), t); };  // looks, shrugs, turns away
  const s2 = (t, u) => { const k = 1 + 0.6 * ease(u); task.scale.set(k, k, k); if (u > 0) F.pose(sam, 'sad', t); };                          // the task grows
  const s3 = (t, u) => { if (u > 0) { F.place(sam, -18, F.sitY(sam, 3), 4, 10); F.pose(sam, F.addpose('sit', 'talk'), t); } };                             // sits, waves it off
  const s4 = (t, u) => {                                                                                                                  // the clock: two minutes
    F.setClock(clk, (2 / 60) * ease(u) * 6); clk.visible = u > 0;
    if (u > 0) { F.place(sam, lerp(-14, -6, ease(u)), 0, 2, 30); F.pose(sam, u < 0.7 ? F.walkpose(t) : 'think', t); if (u < 0.7) F.walkBob(sam, t); }
  };
  const s5 = (t, u) => {                                                                                                                  // Sam pushes the block
    task.position.set(5 + 3 * ease(u), 0, -2);
    if (u > 0) { F.place(sam, lerp(-3.5, -1, ease(u)), 0, -2, 90); F.pose(sam, F.addpose('hug', F.walkpose(t, 0.6, 0.6)), t); }
  };
  const s6 = (t, u) => {                                                                                                                  // breaks into small easy pieces; cheer
    task.visible = u <= 0;
    bits.forEach((b, i) => { b.visible = u > 0; b.position.set(7 + ((i % 4) - 1.5) * 3.6 * (1 + ease(u)), 0, -2 + Math.floor(i / 4) * 3.6 * (1 + ease(u))); });
    if (u > 0) { F.place(sam, 0, 0, 2, 10); F.pose(sam, 'cheer', t); }
  };
  const s7 = (t, u) => { if (u > 0) { F.place(sam, 2, 0, 4, -15); F.pose(sam, 'talk', t); } };

  return {
    cast: { SAM: sam },
    update: (t) => { F.walkBob(sam, t, 1, 0); F.face(sam, t, talk('SAM', t)); },
    shots: [
      { line: 0, update: s1, camera: (t, u) => cam([0, 6, 0], lerp(62, 52, ease(u)), 18, lerp(-10, 4, ease(u))), subjects: () => [sam, task] },
      { line: 1, update: s2, camera: (t, u) => cam([1, 7, 0], 58, lerp(28, 14, ease(u)), 12), subjects: () => [sam, task] },
      { line: 2, update: s3, camera: (t, u) => cam([-18, 5, 4], 34, 14, 32), subjects: () => [sam] },
      { line: 3, update: s4, camera: (t, u) => cam([-2, 9, -3], 66, 14, lerp(-4, 4, ease(u))), subjects: () => [sam, clk] },
      { line: 4, update: s5, camera: (t, u) => cam([2, 5, -2], 48, 18, lerp(-35, -20, ease(u))), subjects: () => [sam, task] },
      { line: 5, update: s6, camera: (t, u) => cam([4, 5, 0], lerp(50, 60, ease(u)), 26, -10), subjects: () => [sam, ...bits] },
      { line: 6, update: s7, camera: (t, u) => cam([2, 7, 4], lerp(38, 30, ease(u)), 12, 0), subjects: () => [sam] },
    ],
  };
}
