// Example (figurine format): "Night shelf" - toys come alive, funny skit; two vinyl figurines on a shelf at night.
// Copy the STRUCTURE; invent new casts and sets every time. Recurring cast: keep CAST in ~/.shortvoice/cast/<series>.json.
// script.txt:
//   Every night, when the lights go out, the *shelf* wakes up.
//   MIA: Bo! Did you *hear* that?
//   BO: Relax. It was just the *cat*.
//   It was not just the *cat*.
//   MIA: *Run*!
//   By morning, they were back in place, perfectly *still*.
//   BO: Same time *tomorrow*?
// Optional Sculta prop: copy stories/models/alarm_clock.sculta to <project>/models/, run
// `python3 <repo>/engines/sculta/build.py <project>`, and the clock appears on the shelf (assets/models/alarm_clock.glb).
export const LOOK = 'vinyl';              // vinyl | clay | felt | porcelain  (clay/felt -> STEP = 12)
export const STEP = 0;
export const STAGE = { bg: 0x1c2036, table: null };
export const CAPTION_STYLE = 'wipe';
export const ACCENT = [255, 205, 80];
export const MUSIC = 'playful mysterious pizzicato strings, celesta, soft tiptoe percussion, 95 bpm, sneaky and cute, no vocals';
export const CAST = {
  MIA: { look: LOOK, body: 'chibi', accessory: 'hair', colors: { body: 0xe86f8c, shoe: 0x3b3b58 }, seed: 1 },
  BO: { look: LOOK, body: 'chibi', accessory: 'cap', colors: { body: 0x5fa7d9, shoe: 0xf2a03d }, seed: 2 },
};

async function prop(K, url, o) {  // a Sculta model if the project has built it, else null
  if (!(await fetch('/' + url, { method: 'HEAD' })).ok) return null;
  return K.glb(url, o);
}

export async function build(K, F, scene, lines, T, talk, st) {
  const { v3, lerp, ease } = K;
  F.shelf(scene, { color: 0x7a4d33, w: 90, depth: 12, back: false });
  F.books(scene, -17, 0, -2, 6, 3); F.books(scene, 9, 0, -2, 6, 8);
  const wall = K.box(200, 120, 1, 0x2e3352, 0.9); wall.position.set(0, 20, -31); scene.add(wall);
  const lamp = F.lamp(scene, -26, 0, 2, { power: 700 });
  const win = F.nightWindow(scene, 0, 6, -30, 30, 36);
  const clock = await prop(K, 'assets/models/alarm_clock.glb', { height: 5 });
  if (clock) { clock.position.set(0, 0, -3); clock.rotation.y = 0; scene.add(clock); }
  const mk = (n) => { const c = CAST[n]; const f = F.figure(c.look, c.body, c.colors, { accessory: c.accessory, seed: c.seed }); scene.add(f); return f; };
  const mia = mk('MIA'), bo = mk('BO'); const cast = { MIA: mia, BO: bo };
  const pw = F.paw(scene);
  const night = () => { st.key.intensity = 0.6; st.key.color.set(0x99b3ff); st.hemi.intensity = 0.5; lamp.userData.light.intensity = 700; win.userData.sky.material.color.set(0x2a3f7a); win.userData.moon.visible = true; win.userData.light.intensity = 900; };
  const morning = () => { st.key.intensity = 3.2; st.key.color.set(0xfff1dc); st.hemi.intensity = 1.1; lamp.userData.light.intensity = 0; win.userData.sky.material.color.set(0x9fd0ff); win.userData.moon.visible = false; win.userData.light.intensity = 0; };

  // update(t) runs first every frame and resets the base state, so any frame can be rendered on its own.
  const update = (t) => {
    night(); F.place(mia, -4, 0, 0, 0); F.place(bo, 4, 0, 0, 0); pw.position.set(45, 6, 1); pw.rotation.set(0, -Math.PI / 2, 0);
    for (const [n, f] of Object.entries(cast)) F.face(f, t, talk(n, t), CAST[n].seed, 'happy');
  };
  const s1 = (t, u) => { for (const f of [mia, bo]) F.pose(f, F.mixpose('stand', 'cheer', Math.max(0, u - 0.5) * 2), t, u > 0.4); };  // frozen toys wake up
  const s2 = (t, u) => { if (u > 0) { F.place(mia, -4, 0, 0, lerp(0, 50, ease(u * 3))); F.pose(mia, 'talk', t); } };
  const s3 = (t, u) => { if (u > 0) { F.place(bo, 4, 0, 0, -40); F.pose(bo, 'shrug', t); } };
  const s4 = (t, u) => { if (u > 0) pw.position.set(lerp(30, 14, ease(Math.min(1, u * 1.6))), 6 + 1.5 * Math.sin(t * 3), 1); };  // the paw slides in
  const s5 = (t, u) => {  // both run along the shelf
    if (u <= 0) return;
    F.place(mia, lerp(-4, -30, ease(u)), 0, 3.5, -90); F.place(bo, lerp(4, -22, ease(u)), 0, 3.5, -90);  // in front of the books
    for (const f of [mia, bo]) { F.pose(f, F.addpose('run', F.walkpose(t, 1.8, 0.8)), t); F.walkBob(f, t, 1.8); }
    pw.position.set(lerp(14, 6, ease(u)), 6, 1);
  };
  const s6 = (t, u) => {  // morning: back in place, stiff
    if (u <= 0) return;
    morning(); pw.position.set(80, 6, 1); F.place(mia, -4, 0, 0, 0); F.place(bo, 4, 0, 0, 0);
    for (const f of [mia, bo]) { F.pose(f, 'stand', t, false); f.userData.J.hips.position.y = f.userData.P.leg[0] + f.userData.P.leg[1] + f.userData.P.foot * 0.5; }
  };
  const s7 = (t, u) => { if (u > 0) { morning(); F.place(bo, 4, 0, 0, -12); F.pose(bo, 'wave', t); } };
  // camera: target, distance, elevation, azimuth (degrees); band = sharp strip half-height, blur = tilt-shift strength
  const cam = (tg, d, e, az, band = 0.1, blur = 12) => ({ pos: K.orbit(tg, d, e, az), look: v3(...tg), band, blur });
  return {
    cast, update,
    shots: [
      { line: 0, update: s1, camera: (t, u) => cam([0, 4, 0], lerp(60, 40, ease(u)), 8, 0, 0.12, 10), subjects: () => [mia, bo] },
      { line: 1, update: s2, camera: () => cam([-2, 4, 0], 26, 6, 18, 0.08, 14), subjects: () => [mia, bo] },
      { line: 2, update: s3, camera: () => cam([3, 4, 0], 24, 6, -16, 0.08, 14), subjects: () => [bo, mia] },
      { line: 3, update: s4, camera: () => cam([8, 5, 0], 48, 10, 10, 0.14, 9), subjects: () => [mia, bo, pw] },
      { line: 4, update: s5, camera: (t, u) => cam([lerp(-2, -24, ease(u)), 4, 0], 44, 12, -20, 0.12, 10), subjects: () => [mia, bo] },
      { line: 5, update: s6, camera: (t, u) => cam([0, 4, 0], lerp(34, 44, ease(u)), 8, 0, 0.12, 10), subjects: () => [mia, bo] },
      { line: 6, update: s7, camera: () => cam([4, 4.5, 0], 20, 5, -8, 0.08, 14), subjects: () => [bo] },
    ],
  };
}
