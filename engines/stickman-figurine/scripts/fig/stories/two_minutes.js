// Fallback port of stories/two_minutes.py (first three shots shown; port the rest the same way).
export const STAGE = { bg: 0xece7df, table: null }; export const STEP = 0; export const CAPTION_STYLE = 'punch'; export const ACCENT = [255, 196, 0];
export function build(K, F, scene, lines, T, talk) {
  const { v3, lerp, ease } = K; F.cyc(scene);
  const sam = F.figure('glossy', 'stick'); sam.position.set(-4, 0, 2); scene.add(sam);
  const task = K.box(8, 8, 8, 0x8c93a3); task.position.set(5, 0, -2); scene.add(task);
  const cam = (tg, d, e, az) => ({ pos: K.orbit(tg, d, e, az), look: v3(...tg) });
  return { cast: { SAM: sam },
    update: (t) => F.face(sam, t, talk('SAM', t)),
    shots: [
      { line: 0, update: (t, u) => { sam.rotation.y = lerp(20, -40, ease(u)) * Math.PI / 180; F.pose(sam, u > 0.4 ? 'shrug' : 'stand', t); }, camera: (t, u) => cam([0, 6, 0], lerp(62, 52, ease(u)), 18, lerp(-10, 4, ease(u))) },
      { line: 1, update: (t, u) => { const k = 1 + 0.6 * ease(u); task.scale.set(k, k, k); if (u > 0) F.pose(sam, 'sad', t); }, camera: (t, u) => cam([1, 7, 0], 58, lerp(28, 14, ease(u)), 12) },
      { line: 2, update: (t, u) => { if (u > 0) F.pose(sam, 'talk', t); }, camera: (t, u) => cam([-2, 6, 2], 34, 14, 8) },
    ] };
}
