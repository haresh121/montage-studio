# Animation: procedural cast, GLB rigs, mocap retargeting

The determinism rule governs everything here: **a frame is a pure function of `t`.** No frame history, no accumulating state, no `AnimationMixer` (it keeps internal time and accumulates offsets, F-066). Stills at 12.3 s, QA sampling and the final render must produce the identical pose.

## 1. Which character system?
| Need | Use |
|---|---|
| Expressive everyman with faces (shock, scream, smug), props in hand, seated, POV arms | **Procedural cast**: `castMember()` in `engine/assets/people.js` |
| A specific designed character (a generated or bought model) moving like a real person | **GLB + mocap**: `glbCharacter()` + `loadMotionLibrary()` |
| A licensed FBX with baked clips (Mixamo-style) | `rigged()` in `engine/assets/rig.js` (bring your own FBX, and see its header for the axis table) |

## 2. Procedural cast (`people.js`, `anim.js`)
```js
import { castMember, POSES, seated, walkPose, blendPose } from '../../engine/assets/people.js';
import { poseSeq, react, alive, act } from '../../engine/core/anim.js';
const hero = castMember('hero'); S.add(hero); const hu = hero.userData;   // hero|friend|woman|doctor|scientist|kid|worker
// inside a beat's do(lt, u, t):
hu.pose(POSES.point);                                    // 24 poses: idle stand point pointUp shrug handsUp surprised facepalm think wave reach holdOut carry cross sit lie scared cheer float fall sleep sick type
hu.pose(seated(POSES.type));                             // any upper body on a seated lower body (seat 0.45 m)
hu.pose(walkPose(t * 5.8, 0.6));                         // phase in rad (~5.8 rad/s ≈ 1.2 m/s), amount 0..1
hu.pose(react(POSES.idle, POSES.surprised, lt));         // anticipation → snap → overshoot → settle
hu.pose(alive(POSES.cross, t));                          // breathing + head drift on a held pose (no dead frames)
hu.pose(poseSeq([[0, POSES.idle], [0.3, POSES.point, 'back'], [1.4, POSES.shrug]], lt));
hu.face('shock');                                        // neutral smile grin shock scared sad angry pain sleep scream smug confused
hu.look(0.3, 0.1); hu.blink(1); hu.hold(phoneObj, 'R');
hu.headWorld(); hu.eyesWorld();                          // world points for cameras / callouts
```
- POV shots (in ~40% of reference videos): `povRig(E, set, heldObject)` from `videos/_kit/v2kit.js`, then `pov.setVisible(true)` inside the beat.
- Walking in place looks floaty (F-060). Move the root at the stride speed and let V-FEET check contact.
- For a "folded arms" or other contact pose, check it from 2 angles. Poses that read from the front can fail from 3/4 (F-061).

## 3. GLB characters (`glbrig.js`)
```js
import { glbCharacter } from '../../engine/assets/glbrig.js';
import { loadMotionLibrary } from '../../engine/core/motion.js';
const lib = await loadMotionLibrary('/assets/anim/quaternius_ual/UAL_Standard.glb');   // baked once, cached
const C = await glbCharacter(E, S, { url: '/assets/models/hero/hero.glb', height: 1.75, name: 'hero', lib }); S.add(C); const cu = C.userData;
```
On load it:
- clones the model and swaps every material for the PS1 shader (base colour resampled to 256 px, posterised to 5 bits, nearest filtering). Tune with `texSize`, `posterize`, `lightMul` (0.8-0.9 for textures authored bright) and `spec`.
- scales the model to `height`, puts its feet on y = 0 and adds a blob shadow.
- maps bones to canonical names (Hips, SpineLow, Chest, Neck, Head, Left/Right Shoulder/Arm/ForeArm/Hand/UpLeg/Leg/Foot/Toe) across Mixamo, Meshy, Rigify, Unreal and Quaternius naming.
- registers its commit on the set, so the pose is applied after your beat runs.

### Per-beat API (all additive layers, rebuilt from the bind pose every commit)
| Call | Does |
|---|---|
| `cu.play('Walk_Loop', lt)` | base clip at time (loops wrap, one-shots clamp) |
| `cu.blend('Walk_Loop', lt, 'Idle_Loop', t, w)` | crossfade; `w` = weight of the second. Ease `w` over 0.3-0.5 s for a stop |
| `cu.over({ RightArm: [x,y,z], RightForeArm: [...] }, w)` | weighted override of limb **directions** (character space: +X = the character's LEFT, +Y up, +Z forward) |
| `cu.look(yaw, pitch)` / `cu.lean(fwd, side)` | additive head turn / torso lean (radians) |
| `cu.speed('Walk_Loop')` | the clip's measured travel speed on THIS character, in m/s. Move the root at exactly this speed and the feet stay planted |
| `cu.duration(clip)` | clip length |
| `cu.ground(false)` / `cu.lift(y)` | disable the foot lock (jumps, sits on furniture) / offset after the lock |
| `cu.walk(phase, amt)` | procedural fallback walk when no clip fits |
| `cu.reset()` | call in the video's `update(t)` every frame |

### Recipes
```js
// walk in, then stop into idle (no skate): position follows the clip's speed until the stop
{ at: 'walked in', set: 's', cam, do: (lt, u, t) => { const stop = 2.0, w = ease((lt - stop) / 0.4);
    C.position.z = -6 + Math.min(lt, stop + 0.2 * w) * cu.speed('Walk_Loop'); cu.blend('Walk_Loop', lt, 'Idle_Loop', t, w); } }
// wave over idle
cu.play('Idle_Loop', t); cu.over({ RightArm: [-0.75, 0.7, 0.12], RightForeArm: [-0.1 + Math.sin(t * 5.5) * 0.55, 1, 0.12] }, ease(lt / 0.6));
// head cock + lean in (creepy/curious)
cu.play('Idle_Loop', t); cu.over({ Neck: [0.5, 1, 0.1] }, k); cu.lean(0.16 * k, 0);
// lunge: walk blending into Push_Loop with arms reaching forward
cu.blend('Walk_Loop', lt + 0.3, 'Push_Loop', lt, w); cu.over({ LeftArm: [0.28, -0.25, 1], RightArm: [-0.28, -0.25, 1] }, 0.6 * w);
```
Mirror a direction for the other arm by negating **x** only. Don't mirror Euler rotations: that gives one-armed poses (F-067). Directions are symmetric by construction.

### How the retargeting works (so you can debug it)
`loadMotionLibrary(url)` loads the GLB's animations, and for every clip samples 30 fps. For each segment (upper arm → elbow, thigh → knee, spine → chest, ...) it records the **direction** in the source's character space (left, up, forward, taken from the hips/legs/neck in rest pose), plus hip and head **orientation deltas** from rest. A direction means the same thing on a T-pose rig and an A-pose rig, so bind-pose differences drop out. Twist isn't carried, which is fine at PS1 resolution. It also measures travel speed from the planted foot sliding back relative to the hips, normalised by leg length.

At playback, `aimBone()` rotates each bone, root to tips, so it points along the stored direction. The head gets its orientation after the neck, and the foot lock pins the lowest foot to the floor.

## 4. Bringing in a new character (the tested path)
1. **Design sheet:** generate or draw a clean **A-pose or T-pose**, full body, front view, neutral light, plain background (image models do this well from a reference still). Only use designs you have the rights to publish.
2. **Image → 3D:** an image-to-3D service with auto-rig (e.g. Meshy; Tripo works similarly). Target 3-8k tris, a humanoid rig and a texture. Download as **GLB**.
3. Put it in `assets/models/<name>/<name>.glb` and add its license to `docs/ASSETS.md`.
4. Point `videos/_cliplab/scene.js` at it (`MODEL = ...`) and run `node render/render.mjs stills _cliplab mid --cols 8 --sheet 0.35`. Check:
   - the console line `BONES {...}`: every canonical limb is present. If a side is missing, see F-077 (prefix eaten) and F-078 (GLTFLoader strips `.`, so `thigh.L` becomes `thighL`). Extend `canonName()` in `engine/core/motion.js` if your rig uses a new pattern.
   - every clip reads correctly: no inverted knees, no arms through the torso, feet on the floor.
   - `SPEEDS`: a walk should be ~1.1-1.5 m/s for a 1.75 m character.
5. Use it in beats. Run `qa` (V-FEET catches floating characters) and preview strips on every animated beat.

## 5. Failure patterns to recognise on sight
| You see | Cause | Fix |
|---|---|---|
| The pose drifts further every frame / differs between stills and video | offsets accumulating (a mixer or additive state) | restore bind pose each commit; `reset()` in `update()` (F-066) |
| One arm right, the other flipped | mirrored Euler | mirror directions (negate x) (F-067) |
| Seated character floating in mid-air | foot lock pins the lowest ankle, knees bent | `ground(false)` + explicit `lift`, or a flat-thigh floor-sit (F-075) |
| A standing beat is crouched / sitting | `update()` applied a default pose and the beat added on top | reset first in beats that change the base pose (F-074) |
| Feet skating | root speed ≠ clip speed | move at `cu.speed(clip)` |
| Character "walks" but slides sideways | clip forward ≠ the root's facing | set `C.rotation.y` so the character's +Z is the travel direction |
| Legless torso on a glitch/noclip exit | removing body parts reads as a broken rig | remove the WHOLE body with visibility stutter + glitch bars, then match-cut (F-076) |
