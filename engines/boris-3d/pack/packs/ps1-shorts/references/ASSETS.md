# Asset Library

Conventions: metres, +Y up, origin at bottom-centre contact point, front faces +Z, builders return a named `THREE.Group`, all randomness seeded. Grounded builders include their own `blobShadow`.

## `engine/assets/interior.js`
| Builder | Notes |
|---|---|
| `room({w,d,h,floor,wall,ceiling,openings,wainscot})` | inward walls, `openings:{n|s|e|w:[{x,w,y0,y1}]}` cut real holes (F-006) |
| `wallWithHoles(len,h,holes,mpr)` | continuous-UV wall with rectangular holes |
| `lightPanel({w,d,color,strength})` | fluorescent troffer (emissive + tube hot-spots) |
| `windowUnit({w,h,panes,sky,sill})` | frame, mullions, emissive sky glass |
| `duskSky({top,mid,low,seed})` | gradient sky + skyline/tree/pole silhouettes |
| `table`, `shellChair`, `counter`, `menuBoard` | diner furniture |

## `engine/assets/home.js`
`bed`, `tvStand` (panelled doors, F-022), `poster` + `posterArt`, `rug`, `desk`, `deskLamp` (`userData.bulb`), `bookshelf`, textures `HT.carpet/wallpaper/duvet`.

## `engine/assets/tech.js`
| Builder | Notes |
|---|---|
| `crtTV({screen})` | curved screen accepts `liveTex`; `userData.screenCenter` for the glow light |
| `greyConsole({lidOpen})` | generic 90s disc console (unbranded), `userData.lid` |
| `gamepad`, `disc({label})` (iridescent sectors, F-024), `jewelCase({art})` | |
| `pcb({w,d,seed})`, `chip({w,d,text,sub,pins})` | instanced pins, laser-etched label |
| `phone({screen})` | slab phone, screen decal |

## `engine/assets/props.js`
`can({label,open,dent})` + `LABELS.cola/lager/lemon` (fictional), `ashtray`, `cigarette({lit,burnt})`, `cigPack`, `poolBall(n)`, `poolTable`, `microwave({on})` (hollow cavity, turntable `userData.update`), `kitchenCounter`.

## `engine/assets/city.js`
`facade(seed)` (map + emissive lit windows), `building({w,d,floors,lit})`, `streetlight` (`userData.lampPos`), `street({len,roadW,walkW})`, `car`, `utilityPole`.
- `sedan({color, trim, accent, lidar, glass})` is the real-scale car (L 4.68, W 1.90, roof 1.56, wheelbase 2.99, seat cushion 0.55). It has an **open, readable interior**: see-through glasshouse, front seats, rear bench, dash and a steering wheel on the driver (+X) side. `userData`: `wheel` (spin with `.rotation.z`), `wheels[]`, `seats.{driver,front,rearL,rearR}` (hip positions; a `seated()` person goes at `[x, hipY - 0.46, z]`), `lidar`, `spin(t, speed)`. With `lidar:true` it's a generic robotaxi (no badges). For overhead cutaways, hide `car_roof`, `car_pillar`, `car_glass` and `lidar`. The old boxy `car()` stays for distant traffic.

## Texture library (`engine/core/tex.js`)
`T.noise, tiles, ceiling, wood, metal, concrete, grass, bark(birch), leaves, label, draw(key,w,h,fn), blob, envSoftbox` + `liveTex(w,h,draw)` for animated screens. All memoised by key.

## v2 additions

### `engine/assets/people.js` (characters)
- `person(opts)` builds a jointed low-poly human at 1.75 m anthropometry (MEASUREMENTS.md). The torso is built from `torsoPrism()` blocks (tapered, 45° chamfered, smooth-shaded sides, flat textured front: pelvis, belly, V-shaped chest), not boxes. It has a procedural face texture (12 expressions, blink, eye look), painted hairline, hair styles `short|long|bun|cap|buzz|bald`, clothing textures (jacket front, jeans twill, plaid, stripes), and a skirt option.
- `POSES` (24): idle, stand, point, pointUp, shrug, handsUp, surprised, facepalm, think, wave, reach, holdOut, carry, cross, sit, lie, scared, cheer, float, fall, sleep, sick, type. Also `seated(p)`, `walkPose(phase, amt)` and `blendPose(a,b,k)`.
- `CAST` / `castMember(key)`: hero (denim jacket), friend, woman, doctor, scientist, kid, worker.
- `povArms()` gives first-person arms (use `povRig` in `videos/_kit/v2kit.js`).

### `engine/assets/head.js` (head v3, used by `person()`)
- `buildHead(o)` builds a sculpted head: a superellipse cross-section per height with radial detail (jaw angle, chin, cheekbones, brow ridge, eye sockets, temples), plus a faceted nose (normals borrowed from the face surface so it doesn't read as a paper wedge) and C-shaped ears (vertex colours darken the inner bowl).
- **One continuous wrap texture** (512×256, cylindrical UV, face at u = 0.5). A static layer (skin, baked socket/cheek/jaw/under-nose shading, nasolabial folds, beard, painted hair region) sits under a dynamic layer (eyes with lids and catch-lights, tapered brows, shaped lips, 12 expressions). This replaces the sphere + planar face projection, which smeared at 3/4 angles (F-052).
- Hair is a volumetric shell from a per-style hairline curve (`short|buzz|bun|long|cap`) with a strand texture and a ragged alpha hairline. It hugs the skull at the sides and back, with volume on top.
- `headSurface(theta, t)` is exported, so props can sit exactly on the face (glasses, masks).

### `engine/assets/clothes.js` (clothing v2)
Baked folds, seams and shading per body part: `chestFront` (tee neckline, open-jacket V with outward lapels), `bellyFront` (pocket flaps, hem), `pelvisFront` (belt, buckle, fly, pockets), `sleeve` (elbow creases, cuffs, or `short` = tee hem with bare arm), `trouser` (side seams, knee creases, hem, denim stitching), `handTex`, `shoeTop` (laces). Limb UV convention: u = 0 at the front, v = 1 at the top. Shoes are now sole + laced upper + toe box.

### `engine/assets/outdoor.js`
`skyDome` (cloud sky, perspective-correct), `house` (1-2 storey, door 2.03 m, windows, gable roof, optional garage), `picketFence` (instanced), `leafyTree`, `signBoard(text)`, `mailbox`.

### `engine/assets/fx.js`
`liquidVoid(VOIDS.flesh|goo|water|purple|circuit|gold)` animated concept backgrounds, `particleCluster` (atoms/cells), `beam`.

### `engine/assets/voxel.js`
`VoxelWorld` (terrain/trees/water, Far Lands generator), `mesh()` with true hidden-face culling (`cull:false` for the comparison), `chunkMeshes` (16×16 chunks), and an original block atlas (not Mojang art).

### `engine/assets/lab.js`
`oscilloscope` (live phosphor screen + knobs), `phosphor()` beam simulator (persistence, trigger, time zoom), `functionGenerator`, `breadboard`, `probeCable`.

### `engine/assets/chip.js`
`dieCity` (live circuit-trace texture with synchronised clock pulses + logic blocks), `pcTower`, `keyboard`.

### `videos/_kit/v2kit.js`
`office90s` (dressed bright 90s office with the hero seated at a CRT, plus jelly), `voidSet`, `photoScreen`, `povRig`, `jelly`, `daySky`.


### `engine/assets/rig.js` (imported rigged characters in videos)
- `await rigged(E, set, { skin: 'HS_CHARA_hero.png' })` returns a Group (one clone per set; the FBX + texture load is cached). It registers its own commit in the set's `onUpdate`, so the per-frame order is: the video's `update()` calls `userData.reset(t)`, the beat sets the state, the set commits.
- State API (all additive on the idle clip, re-applied from scratch every commit):
  - `pose({Bone:[x,y,z]})`: bone-local Euler offsets, for small tweaks and legs (`RPOSES`: lookUp, lookDown, crouch, sit).
  - `aim({Bone:[x,y,z]})`: point a bone at a character-space direction (+X = the character's left, +Y up, +Z forward). Symmetric by construction (`symAim`). `APOSES`: scared, hug, shrug, pushWall, typing, armsUp, armsOut, handOnWall, point, phone, rubEyes.
  - `walk(phase, amt)` (phase in radians, ~5.8 rad/s for 1.2 m/s), `look(yaw, pitch)`, `clip('idle'|'turn', t)`.
  - `ground(bool)` foot-locks the lowest ankle to the floor (default on). `lift(y)` offsets after the lock (falls, sinking). `lying(bool)`.
- `headWorld()` / `eyesWorld()` and a `userData.rig` shim, so `E.camFor` and V-FEET treat it like our procedural cast. It has a blob contact shadow.
- Axis conventions were measured with a numeric probe in `videos/_riglab` (the rig.js header has the table).

### Backrooms kit (`videos/_kit/brkit.js`, `brsets.js`, `brliminal.js`, `brgame.js`): all original designs
- `backroomsLevel(E, name, o)`: the mono-yellow maze. It has our own wallpaper/carpet/ceiling textures, instanced troffers (a few flicker, and `flick[i].force` overrides them per beat), damp carpet decals and ceiling-leak drips. Grid walls are 2.4 m. Reliable spaces: the main corridor (x ±1.2), the side turn at z −13.2 and the pillared hall. Options: `segments` (authored layout), `unfinished` (stud walls + missing ceiling tiles), `pillars`, `flick`, `wetSpots`.
- `photoRoom(E, name)`: an authored yellow room, "the photo" of short #1 (F-068).
- `brsets.js`: `nightRoom` (2019 flat-panel or 1993 CRT bedroom, rigged hero, optional corkboard), `detectiveRoom`, `corkboard`, `sofa`, `priceTag`, `hobbyShelf`.
- `brliminal.js`: `mallSet` (empty night mall, generic shop words), `liminalSet` (school hallway x=0 / waiting room x=40 / office floor x=80), `brainVoid` (low-poly brain + billboard memory cards), `exitDoor` (`seal(k)` wallpapers over it), `shadowFigure` (a generic silhouette, deliberately not any fan-canon entity).
- `brgame.js`: `gameLevel` (a 90s-style stone level made of SINGLE-SIDED 2×3 m wall panels, for the noclip demos) and `drawGun` (an original pixel pistol + HUD overlay).
- UI painters (`UI.thread`, `UI.archive`, `UI.blog`): original layouts with fictional names ("/weird/", "Hal's Hobbies").

### `engine/assets/glbrig.js` (any rigged GLB humanoid, e.g. Meshy auto-rigs)
- `await glbCharacter(E, set, { url, height })`: loads, clones and re-materials the model with our PS1 shader (base colour resampled to 256 px, posterised, nearest filtering). Scales it to `height`, adds a blob shadow and registers its commit on the set.
- Direction-only control, so no per-rig axis measurements are needed. Each commit restores the bind pose, then applies `aim({Bone:[x,y,z]})`, `walk(phase, amt)` (limb directions), `look(yaw, pitch)` (aims the head by its `headfront` marker; a swing on head→head_end can only tilt), `lean(fwd, side)`, `lift(y)` and the foot lock.
- Bone names are canonicalised across rigs (Mixamo, Meshy, Unreal-style): the chest is taken as the neck's parent (Meshy numbers its spine bottom-up), and prefixes are stripped only with a separator (F-077).

### Motion library: `engine/core/motion.js` + `assets/anim/quaternius_ual/`
- **Source:** Quaternius *Universal Animation Library* (Standard, free), **CC0 1.0**: commercial use, no attribution required (`assets/anim/quaternius_ual/License.txt`). Downloaded from the OpenGameArt mirror. 46 clips, including Idle_Loop, Walk_Loop, Walk_Formal_Loop, Jog/Sprint, Push_Loop, Punch_*, Crouch_*, Sitting_*, Idle_Talking_Loop, Interact and Hit_*.
- **Retargeting by direction:** `loadMotionLibrary(url)` bakes every clip at 30 fps into character-space limb directions, plus hip and head orientation deltas. Any humanoid rig can replay them, whatever its bone axes or bind pose. The T-pose library drives A-pose rigs (e.g. Meshy auto-rigs), and Mixamo, Meshy and Rigify bone names are canonicalised by `canonName()`. Each clip also stores its measured travel speed, so `u.speed(clip)` gives m/s on the target character and moving at that speed keeps the feet planted.
- **Playback (`glbrig.js`):**
  - `play(clip, t)` and `blend(a, ta, b, tb, w)` for crossfades
  - `over({Bone: dir}, w)` for weighted layers, e.g. a wave over idle
  - `look(yaw, pitch)` and `lean(fwd, side)`, additive
  - the foot lock
- The FBX hero (`rig.js`) doesn't use it yet. Porting would mean wrapping its sampler the same way.
