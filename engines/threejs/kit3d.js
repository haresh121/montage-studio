// kit3d.js - helpers for "build-up" 3D explainers (one object fixed one problem at a time, in a cosy toy room).
// Import in a scene module:  import * as K from "/kit3d.js";
// Everything is deterministic (no clocks, no Math.random) and cheap enough for software GL.
//
//   K.setup(THREE, ctx, {wall, floorA, floorB, rug})  -> {room, lights}  stylised room: walls, wainscot, checker floor,
//                                                        rug, plant, shelf, picture frame, lamp; soft shadows
//   K.mat(THREE, color, opts)                         toy plastic material (slightly glossy)
//   K.prop(THREE, {blades, radius, color, twist})       propeller group (spin it with .rotation.y)
//   K.motor(THREE, {color})                            small motor can with a shaft
//   K.particles(THREE, {count, color, size, box})       air/dust points; call .step(T, speed, dir) every frame
//   K.p(T, at, dur)        0..1 progress of a change that starts at project time 'at' (eased); 0 before, 1 after
//   K.pop(obj, T, at)      scale-in with overshoot (call every frame)
//   K.ease / K.lerp / K.clamp
//   K.orbit(camera, T, {target, radius, height, start, speed})  slow orbit around the subject
//   await K.glb(THREE, "assets/models/gear.glb", {height, shadows})  a Sculta model (studio models PROJ) as a Group;
//                          part names from the .sculta file are kept, so g.getObjectByName("pinion") finds a part

import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const ease = (k) => (k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2);
export const back = (k) => { const c = 2.2; return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2); };
export const p = (T, at, dur = 0.6) => (at == null ? 0 : ease(clamp((T - at) / dur)));

export function pop(obj, T, at, dur = 0.45, s = 1) {
  const k = at == null ? 0 : clamp((T - at) / dur);
  obj.visible = k > 0;
  obj.scale.setScalar(Math.max(0.0001, back(k) * s));
}

export function mat(THREE, color, o = {}) {
  return new THREE.MeshStandardMaterial({ color, roughness: o.rough ?? 0.45, metalness: o.metal ?? 0.05, ...o.extra });
}

function canvasTex(THREE, w, h, draw, rep) {
  const cv = document.createElement("canvas"); cv.width = w; cv.height = h; draw(cv.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace;
  if (rep) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep[0], rep[1]); }
  t.anisotropy = 4; return t;
}

export function setup(THREE, ctx, o = {}) {
  const { scene, renderer } = ctx;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMappingExposure = o.exposure ?? 1.05;
  scene.background = new THREE.Color(o.bg ?? 0x3a2a20);
  const room = new THREE.Group(); scene.add(room);
  const wallC = o.wall ?? "#9b6a45", trim = o.trim ?? "#6e4529";
  // floor: big checker
  const floorTex = canvasTex(THREE, 256, 256, (c, w, h) => {
    c.fillStyle = o.floorA ?? "#e9dcc4"; c.fillRect(0, 0, w, h); c.fillStyle = o.floorB ?? "#b89870";
    c.fillRect(0, 0, w / 2, h / 2); c.fillRect(w / 2, h / 2, w / 2, h / 2);
  }, [8, 8]);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(24, 24), new THREE.MeshStandardMaterial({ map: floorTex, roughness: 0.8 }));
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; room.add(floor);
  // rug: round, red with a yellow ring
  const rugTex = canvasTex(THREE, 512, 512, (c, w) => {
    const g = (r, col) => { c.fillStyle = col; c.beginPath(); c.arc(w / 2, w / 2, r, 0, 7); c.fill(); };
    g(254, o.rugA ?? "#c8392b"); g(214, o.rugB ?? "#f2b632"); g(196, o.rugA ?? "#c8392b"); g(120, o.rugC ?? "#e0603a");
  });
  const rug = new THREE.Mesh(new THREE.CircleGeometry(3.2, 64), new THREE.MeshStandardMaterial({ map: rugTex, roughness: 1, transparent: true }));
  rug.rotation.x = -Math.PI / 2; rug.position.y = 0.01; rug.receiveShadow = true; room.add(rug);
  // walls with wainscot and baseboard (back + left)
  const wallM = mat(THREE, wallC, { rough: 0.9 }), trimM = mat(THREE, trim, { rough: 0.7 });
  const mkWall = (w, rotY, x, z) => {
    const g = new THREE.Group();
    const wall = new THREE.Mesh(new THREE.PlaneGeometry(w, 9), wallM); wall.position.y = 4.5; wall.receiveShadow = true; g.add(wall);
    const wain = new THREE.Mesh(new THREE.BoxGeometry(w, 2.2, 0.12), mat(THREE, o.wain ?? "#7a4d30", { rough: 0.8 })); wain.position.set(0, 1.1, 0.06); g.add(wain);
    const rail = new THREE.Mesh(new THREE.BoxGeometry(w, 0.14, 0.2), trimM); rail.position.set(0, 2.25, 0.1); g.add(rail);
    for (let k = -w / 2 + 1.2; k < w / 2; k += 2.4) { const pn = new THREE.Mesh(new THREE.BoxGeometry(1.8, 1.5, 0.05), trimM); pn.position.set(k, 1.05, 0.14); g.add(pn); }
    g.rotation.y = rotY; g.position.set(x, 0, z); room.add(g); return g;
  };
  mkWall(24, 0, 0, -7); mkWall(24, Math.PI / 2, -8, 0);
  // picture frame on the back wall
  const art = canvasTex(THREE, 256, 192, (c, w, h) => {
    c.fillStyle = "#8fc6e8"; c.fillRect(0, 0, w, h); c.fillStyle = "#6aa84f"; c.beginPath(); c.moveTo(0, h); c.lineTo(w * 0.35, h * 0.45); c.lineTo(w * 0.6, h * 0.75); c.lineTo(w * 0.8, h * 0.5); c.lineTo(w, h); c.fill();
    c.fillStyle = "#ffd75e"; c.beginPath(); c.arc(w * 0.75, h * 0.25, 18, 0, 7); c.fill();
  });
  const frame = new THREE.Group();
  frame.add(new THREE.Mesh(new THREE.BoxGeometry(2.6, 2.0, 0.12), mat(THREE, "#3b2416")));
  const pic = new THREE.Mesh(new THREE.PlaneGeometry(2.2, 1.6), new THREE.MeshStandardMaterial({ map: art, roughness: 0.9 })); pic.position.z = 0.07; frame.add(pic);
  frame.position.set(2.6, 4.6, -6.9); room.add(frame);
  // shelf with books on the left wall
  const shelf = new THREE.Group();
  const board = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.12, 3), trimM); shelf.add(board);
  ["#2f6db5", "#e0a526", "#c8392b", "#3c8d4a", "#7b4ea3"].forEach((c, k) => {
    const b = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.7 + (k % 3) * 0.12, 0.22), mat(THREE, c)); b.position.set(0, 0.42 + (k % 3) * 0.06, -1.1 + k * 0.28); b.castShadow = true; shelf.add(b);
  });
  shelf.position.set(-7.7, 3.6, -2.5); room.add(shelf);
  // potted plant in the corner
  const plant = new THREE.Group();
  const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 0.42, 0.9, 24), mat(THREE, "#c76b3a")); pot.position.y = 0.45; pot.castShadow = true; plant.add(pot);
  for (let k = 0; k < 9; k++) {
    const leaf = new THREE.Mesh(new THREE.SphereGeometry(0.42, 12, 8), mat(THREE, k % 2 ? "#3f8f46" : "#57a85a", { rough: 0.7 }));
    const a = k * 2.399; leaf.scale.set(0.6, 1.4, 0.35); leaf.position.set(Math.cos(a) * 0.35, 1.3 + (k % 3) * 0.35, Math.sin(a) * 0.35);
    leaf.rotation.set(Math.sin(a) * 0.5, a, Math.cos(a) * 0.5); leaf.castShadow = true; plant.add(leaf);
  }
  plant.position.set(-6.6, 0, -5.6); room.add(plant);
  // lights: warm key with soft shadows, cool fill, bounce
  const key = new THREE.DirectionalLight(0xfff0dc, 2.6); key.position.set(5, 11, 7); key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024); Object.assign(key.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 1, far: 40 }); key.shadow.radius = 4;
  scene.add(key);
  scene.add(new THREE.HemisphereLight(0xffe7c8, 0x5a3a28, 1.1));
  const fill = new THREE.DirectionalLight(0xb9d4ff, 0.6); fill.position.set(-6, 4, 8); scene.add(fill);
  return { room, key, floor, rug };
}

export function prop(THREE, o = {}) {
  const g = new THREE.Group(), n = o.blades ?? 2, r = o.radius ?? 1, m = mat(THREE, o.color ?? "#e8e8e8", { rough: 0.35 });
  const hub = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.09, r * 0.09, r * 0.12, 16), mat(THREE, o.hub ?? "#333333")); g.add(hub);
  for (let k = 0; k < n; k++) {
    const blade = new THREE.Mesh(new THREE.BoxGeometry(r, r * 0.025, r * 0.16), m);
    blade.geometry.translate(r / 2, 0, 0); blade.rotation.y = (k / n) * Math.PI * 2; blade.rotation.x = o.twist ?? 0.32;
    blade.castShadow = true; g.add(blade);
  }
  return g;
}

export function motor(THREE, o = {}) {
  const g = new THREE.Group();
  const can = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.36, 24), mat(THREE, o.color ?? "#222831", { metal: 0.4, rough: 0.35 })); can.castShadow = true; g.add(can);
  const band = new THREE.Mesh(new THREE.CylinderGeometry(0.225, 0.225, 0.08, 24), mat(THREE, o.band ?? "#e74c3c")); band.position.y = 0.08; g.add(band);
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.2, 8), mat(THREE, "#bbbbbb", { metal: 0.8 })); shaft.position.y = 0.27; g.add(shaft);
  return g;
}

export function particles(THREE, o = {}) {
  const n = o.count ?? 400, box = o.box ?? [3, 2, 3], pos = new Float32Array(n * 3), seed = [];
  for (let i = 0; i < n; i++) seed.push([((i * 0.618034) % 1), ((i * 0.754877) % 1), ((i * 0.569840) % 1)]);
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  const pts = new THREE.Points(g, new THREE.PointsMaterial({ color: o.color ?? 0xffffff, size: o.size ?? 0.06, transparent: true, opacity: o.opacity ?? 0.75, depthWrite: false }));
  // step: dir 'down' (air pushed down, spreads at the floor), 'out' (radial leak), 'back' (thrust jet along +z)
  pts.step = (T, speed = 1, dir = "down", origin = [0, 0, 0]) => {
    for (let i = 0; i < n; i++) {
      const [a, b, c] = seed[i], k = (a + T * speed * (0.4 + b * 0.6)) % 1, ang = c * Math.PI * 2;
      let x, y, z;
      if (dir === "down") { const r = 0.2 + k * k * box[0]; x = Math.cos(ang) * r * (0.3 + k); y = box[1] * (1 - k); z = Math.sin(ang) * r * (0.3 + k); }
      else if (dir === "out") { const r = box[0] * (0.55 + k * 0.6); x = Math.cos(ang) * r; y = 0.05 + b * 0.15; z = Math.sin(ang) * r; }
      else { x = (c - 0.5) * box[0] * (0.3 + k); y = (b - 0.5) * box[1] * (0.3 + k); z = k * box[2]; }
      pos.set([x + origin[0], y + origin[1], z + origin[2]], i * 3);
    }
    g.attributes.position.needsUpdate = true;
  };
  return pts;
}

export function orbit(camera, T, o = {}) {
  const t = o.target ?? [0, 1, 0], r = o.radius ?? 9, h = o.height ?? 3.2, a = (o.start ?? 0.55) + T * (o.speed ?? 0.035);
  camera.position.set(t[0] + Math.sin(a) * r, t[1] + h, t[2] + Math.cos(a) * r);
  camera.lookAt(t[0], t[1], t[2]);
}

const _glb = new Map();
export async function glb(THREE, url, o = {}) {
  if (!_glb.has(url)) _glb.set(url, new GLTFLoader().loadAsync("/" + url.replace(/^\/+/, "")));
  const g = (await _glb.get(url)).scene.clone(true);
  g.traverse((m) => { if (m.isMesh) { m.castShadow = o.shadows ?? true; m.receiveShadow = o.shadows ?? true; } });
  if (o.height) {
    const b = new THREE.Box3().setFromObject(g), h = b.max.y - b.min.y;
    if (h > 0) g.scale.setScalar(o.height / h);
  }
  return g;
}
