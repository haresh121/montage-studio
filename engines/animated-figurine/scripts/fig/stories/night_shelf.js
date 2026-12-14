// Fallback port of stories/night_shelf.py (first two shots; port the rest the same way).
export const STAGE = { bg: 0x1c2036, table: null }; export const STEP = 0; export const CAPTION_STYLE = 'wipe'; export const ACCENT = [255, 205, 80];
export function build(K, F, scene, lines, T, talk) {
  const { v3, lerp, ease } = K; const board = K.box(90, 1.2, 12, 0x7a4d33); board.position.y = -1.2; scene.add(board);
  const mia = F.figure('vinyl', 'chibi', { body: 0xe86f8c, shoe: 0x3b3b58 }, { accessory: 'hair' }); mia.position.set(-4, 0, 0); scene.add(mia);
  const bo = F.figure('vinyl', 'chibi', { body: 0x5fa7d9, shoe: 0xf2a03d }, { accessory: 'cap' }); bo.position.set(4, 0, 0); scene.add(bo);
  const cam = (tg, d, e, az) => ({ pos: K.orbit(tg, d, e, az), look: v3(...tg), band: 0.1, blur: 12 });
  return { cast: { MIA: mia, BO: bo },
    update: (t) => { F.face(mia, t, talk('MIA', t), 1); F.face(bo, t, talk('BO', t), 2); },
    shots: [
      { line: 0, update: (t, u) => [mia, bo].forEach((f) => F.pose(f, u > 0.5 ? 'cheer' : 'stand', t)), camera: (t, u) => cam([0, 4, 0], lerp(60, 40, ease(u)), 8, 0) },
      { line: 1, update: (t, u) => { if (u > 0) { mia.rotation.y = 50 * Math.PI / 180 * ease(u * 3); F.pose(mia, 'talk', t); } }, camera: (t, u) => cam([-2, 4, 0], 26, 6, 18) },
    ] };
}
