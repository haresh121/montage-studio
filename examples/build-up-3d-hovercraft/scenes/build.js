// Leaf blower -> hovercraft, one fix at a time. Shared by every scene; T = project time, so the build state carries over.
import * as K from "/kit3d.js";

export function init(THREE, ctx) {
  const { scene, camera, cues: c, anchors } = ctx;
  K.setup(THREE, ctx);
  const craft = new THREE.Group(); scene.add(craft);

  // the leaf blower: orange body, black motor cover, handle, long nozzle pointing down
  const blower = new THREE.Group(); craft.add(blower);
  const body = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.62, 1.15), K.mat(THREE, "#ff8a1c")); body.position.y = 1.25; body.castShadow = true; blower.add(body);
  const cover = new THREE.Mesh(new THREE.BoxGeometry(0.82, 0.3, 0.55), K.mat(THREE, "#26282d")); cover.position.set(0, 1.62, -0.25); cover.castShadow = true; blower.add(cover);
  const handle = new THREE.Mesh(new THREE.TorusGeometry(0.3, 0.06, 10, 24, Math.PI), K.mat(THREE, "#26282d")); handle.position.set(0, 1.62, 0.22); handle.rotation.y = Math.PI / 2; blower.add(handle);
  const nozzle = new THREE.Group(); nozzle.position.y = 0.94; blower.add(nozzle);   // pivot at the body: scale.y shortens it
  const tube = new THREE.Mesh(new THREE.CylinderGeometry(0.13, 0.17, 0.94, 20), K.mat(THREE, "#d9d9d9")); tube.position.y = -0.47; tube.castShadow = true; nozzle.add(tube);
  const tip = new THREE.Object3D(); tip.position.y = -0.94; nozzle.add(tip);
  const top = new THREE.Object3D(); top.position.y = 2.0; blower.add(top);

  // board, skirt, thrust fan, rudder (hidden until their cue)
  const board = new THREE.Mesh(new THREE.CylinderGeometry(1.5, 1.5, 0.08, 48), K.mat(THREE, "#c99a63", { rough: 0.8 })); board.position.y = 0.34; board.castShadow = true; craft.add(board);
  const edge = new THREE.Object3D(); edge.position.set(1.5, 0, 0); board.add(edge);
  const skirt = new THREE.Mesh(new THREE.TorusGeometry(1.5, 0.17, 14, 64), K.mat(THREE, "#1e1f22", { rough: 0.6 })); skirt.rotation.x = Math.PI / 2; skirt.position.y = 0.2; skirt.castShadow = true; craft.add(skirt);
  const skirtPt = new THREE.Object3D(); skirtPt.position.set(-1.1, 1.1, 0); skirt.add(skirtPt);
  const fan = new THREE.Group(); fan.position.set(0, 1.0, -1.05); craft.add(fan);
  const duct = new THREE.Mesh(new THREE.TorusGeometry(0.55, 0.08, 12, 40), K.mat(THREE, "#2f6db5")); duct.castShadow = true; fan.add(duct);
  const post = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.62, 0.1), K.mat(THREE, "#2f6db5")); post.position.y = -0.6; fan.add(post);
  const rotor = K.prop(THREE, { blades: 3, radius: 0.5, color: "#f2f2f2" }); rotor.rotation.x = Math.PI / 2; fan.add(rotor);
  const rudder = new THREE.Group(); rudder.position.set(0, 1.0, -1.32); craft.add(rudder);
  const fin = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.8, 0.42), K.mat(THREE, "#e74c3c")); fin.position.z = -0.21; fin.castShadow = true; rudder.add(fin);

  // air: pushed down from the nozzle, then leaking out under the board, then a jet out of the back fan
  const air = K.particles(THREE, { count: 420, color: 0xdff3ff, size: 0.05, box: [1.6, 0.9, 1] }); scene.add(air);
  const jet = K.particles(THREE, { count: 260, color: 0xdff3ff, size: 0.045, box: [0.9, 0.9, 2.6] }); fan.add(jet); jet.rotation.y = Math.PI;

  Object.assign(anchors, { top, tip, edge, skirt: skirtPt, fan, rudder: fin });
  const at = (k) => c[k] ?? 1e9;

  return (t) => {
    const T = ctx.t0 + t;
    const hasBoard = T >= at("board");
    // before the board: the blower stands on its nozzle and only shakes
    const shake = hasBoard ? 0 : Math.sin(T * 70) * 0.012;
    nozzle.scale.y = K.lerp(1, 0.32, K.p(T, at("board"), 0.5));      // the nozzle now just reaches the board
    blower.position.y = K.lerp(0, -0.62, K.p(T, at("board"), 0.5));
    blower.position.x = shake; blower.position.z = K.lerp(0, 0.35, K.p(T, at("board"), 0.5));
    K.pop(board, T, at("board"));
    K.pop(skirt, T, at("skirt"));
    K.pop(fan, T, at("second"));
    K.pop(rudder, T, at("rudder"));
    // hovering: a little lift with the board, a real cushion with the skirt
    const lift = 0.05 * K.p(T, at("lifts"), 0.8) + 0.16 * K.p(T, at("hovers"), 0.9);
    craft.position.y = lift + (lift > 0 ? Math.sin(T * 3.1) * 0.012 : 0);
    // driving: the thrust fan pushes it forward, the rudder steers it
    const go = Math.max(0, T - at("thrust"));
    const steer = T > at("left") ? Math.sin((T - at("left")) * 1.5) * 0.45 : 0;
    rudder.rotation.y = steer;
    craft.rotation.y = -steer * 0.35 * Math.min(1, go);
    craft.position.z = Math.min(2.2, go * 0.25); craft.position.x = -Math.sin(Math.min(go, 6) * 0.5) * 0.5 * (T > at("left") ? 1 : 0);
    rotor.rotation.y = T * 40;
    // air particles
    if (!hasBoard) { air.visible = true; air.step(T, 1.4, "down", [craft.position.x, 0, craft.position.z]); air.material.opacity = 0.8; }
    else { air.visible = true; air.step(T, T > at("skirt") ? 0.5 : 1.6, "out", [craft.position.x, 0, craft.position.z]);
           air.material.opacity = T > at("skirt") ? 0.25 : 0.8; }
    jet.visible = T > at("second") + 0.3; if (jet.visible) jet.step(T, 2.2, "back", [0, 0, 0.1]);
    // camera: slow orbit that frames the craft low in the shot, a touch closer while parts are added
    const close = 0.6 * K.p(T, at("skirt"), 1.2) - 0.6 * K.p(T, at("congrats"), 1.5);
    K.orbit(camera, T, { target: [craft.position.x * 0.6, 1.25, craft.position.z * 0.6], radius: 11.5 - close * 1.5, height: 2.4, start: 1.05, speed: 0.018 });
  };
}
