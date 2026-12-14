# Engine & library API

Contents: 1. Coordinate conventions · 2. engine.js · 3. char2.js (cast) · 4. Poses · 5. Faces · 6. assets.js / assets2.js (props & sets) · 7. hallSet · 8. shotkit.js · 9. main.js render loop

## 1. Conventions
- Units are metres; +Y is up. Characters and most props face **+Z** (the camera at +Z sees their front).
- `rotation.y = θ` turns a character's forward vector to `(sin θ, 0, cos θ)`. So facing −Z is `Math.PI`, facing +X is `π/2`, and facing toward point (dx, dz) is `Math.atan2(dx, dz)`.
- Internal render resolution is `RW×RH` = 960×540. Output is `OUT_W×OUT_H` = 1920×1080. Vertex snapping is on a 480×270 grid (`G.uSnap`).
- Colours are plain display values (color management is off). `0xffffff` means white on screen.

## 2. engine.js
**Maths:** `clamp, lerp, ss (smoothstep), smoother, range(t,a,b)→0..1, easeOutBack, easeOutCubic, easeInCubic, easeOutElastic, pop(t, start, dur)` (a springy 0→1 for "things popping in"), `rng(seed)` (a deterministic PRNG that returns a function), `hash(n)`.

**Lighting.** All materials share global uniforms. Call once per frame in `update`:
```js
setLights({ amb, sky, ground,                      // hemisphere ambient (hex)
  dirs: [{ dir: [x,y,z], col }, …up to 2],
  pts:  [{ pos: [x,y,z], col, range }, …up to 6],   // quadratic falloff to 0 at range
  fog, fogNear, fogFar })
setPoint(i, pos, col, range)   lerpColor(a, b, t) -> THREE.Color
```
Per-vertex lighting means big flat planes need subdivision to catch point lights: `geo.plane(w, h, segX, segY)`. Surfaces below 0.75 m that aren't floors get a height-based darkening (fake ambient occlusion); set `ao: false` to turn it off.

**Materials:** `mat(color, opts)` returns the PS1 ShaderMaterial. Options:
`map` (texture) · `rep: [u, v]` (repeat) · `unlit` (emissive, full bright) · `emissive` (hex added) · `fogAmt` (0..1, 0 for skies and signs) · `opacity` · `transparent` · `side` · `depthWrite` · `vertexColors` · `snap: false` (no vertex wobble, for skies and stars) · `affine` (0..1 PS1 texture warp) · `ao: false` · `blend` (use the texture's alpha as soft alpha instead of an alpha-test cutout) · `additive` (additive glow; implies blend and no depth write) · `decal` (polygon offset for things lying on surfaces).
Change at runtime with `setCol(m, c)`, `setEm(m, c)`, and `m.uniforms.uUvOff.value` (scroll a texture: reels, marquees) or `m.uniforms.uOpacity.value`.

**Geometry** (faceted normals): `geo.box(w,h,d)`, `cyl(rTop,rBot,h,segs,open)`, `sph(r,ws,hs)`, `hemi`, `cone(r,h,s)`, `plane(w,h,sx,sy)`, `ico(r)`, `torus(r,t,rs,ts)`, `oct(r)`.
`mesh(geo, mat, x,y,z, parent)`, `grp(parent, x,y,z)`, `box(parent, w,h,d, colorOrMat, x,y,z, matOpts)`.

**Textures:** `canvasTex(w, h, (ctx, w, h) => {…}, { mip, clamp })` gives a nearest-filtered CanvasTexture (`mip: true` for floors and walls to stop shimmer). Keep them small: 16-128 px. `radialTex(soft)` is a soft blob used for glows, pools and shadows.

**Pixel font & signs:** `FONT`, `drawText(ctx, str, x, y, scale, color, align)`, `drawTextOutlined(…)`, `textWidth(str, scale)`.
- `textSign(str, { px, color, bg, border, outline, h, unlit })` is a plane sized by height `h`.
- `dynSign(w, h, canvasW, canvasH, draw)` is a live display: call `m.userData.set(key)`, and it only redraws when the key changes (counters, scoreboards, monitors).

**Camera:**
- `newCam(fov)`.
- `camKeys(cam, t, [[time, [px,py,pz], [tx,ty,tz], fov], …], { ease, roll, shake })` interpolates keyframes with a smoother ease.
- `handheld(cam, t, amount)` adds a subtle drift. Call it after `camKeys`.

**Billboards:** set `obj.userData.bb = true` and the render loop turns it to face the camera every subframe. Don't copy `cam.quaternion` inside `update` yourself: the camera may not have moved yet that frame, and the object ends up facing the wrong way and showing mirrored.

**Misc:** `disposeScene(scene)` (automatic on scene change), `EXPR` (the expression table), `P` (poses), `pose`, `mixPose`. `makeChar` is the old chibi rig from V1; prefer `makeChar2`.

## 3. char2.js: characters
`makeChar2(opts)` returns `ch` with fields `{ root, shadow, hips, spine, neck, head, torso, legs:[{hip,knee}], arms:[{sh,el,hand}], setFace }`.
`arms[0]` is on the character's −X side (screen-left when they face a camera at +Z), `arms[1]` on +X. Attach props by reading `wp(ch.arms[1].hand)` each frame.

Options (all optional):

| group | keys |
|---|---|
| body | `female`, `skin`, `build` (shoulder width), `belly`, `seed` (blink/eye timing), `noShadow` |
| clothes | `top`, `sleeve`, `shortSleeve`, `tee`, `pants`, `jeans` (denim texture), `shoes`, `sneakers`, `heels`, `dress` (colour; bare legs + skirt), `fur` (collar), `pearls`, `chain`, `ring` |
| suit | `jacket` (lapels, buttons, shirt V, cuffs), `shirt`, `tie`, `tieTex`, `bowtie`, `vest`, `pocket`, `collar` |
| head | `hairStyle` ('short' 'slick' 'bald' 'blonde' 'updo'), `hair`, `brow`, `beard` (colour), `stubble`, `mustache`, `glasses`, `iris` ('#hex'), `cigar` |

Ready-made cast from the example: `makeBoss, makeHostC, makeWaiter, makeWoman(fancy), makeRoller, makeWorker, makeNPC(seed)` (random patrons). Copy one and restyle it for a new story.
Standing hip height is 0.94 m and head centre is about 1.62 m. Seated, use `P2.sit()`: hips at about 0.52 m, which fits `chair2`, whose seat top is at 0.55. Place the character root at the chair position; for a table seat facing −Z, set `rotation.y = π`.
`blob(parent, rx, rz, alpha)` gives a soft floor shadow for any prop.

## 4. Poses
`pose(ch, p)` sets absolute joint angles (radians). Anything left out keeps its rest value. Combine with spreads, e.g. `{ ...P.idle(lt), ...P.drinkR(0.5), ny: 0.3 }`. `mixPose(a, b, t)` blends two poses.

| key | joint | sign |
|---|---|---|
| `lsx` `rsx` | shoulder pitch | **negative raises the arm forward**; about −1.5 is horizontal, −2.8 overhead |
| `lsz` `rsz` | shoulder roll | left arm out = **negative** `lsz`, right arm out = **positive** `rsz` |
| `lex` `rex` | elbow | negative bends the forearm forward/up |
| `lhx` `rhx` | hip | negative swings the leg forward |
| `lkx` `rkx` | knee | positive bends the knee |
| `spx spy spz` | spine | +x leans forward |
| `nx ny nz` | neck/head | +x looks down, ±y turns, ±z tilts |
| `hy` | hip height offset | negative crouches or sits |
| `hx hry hz` | pelvis rotation | |

Presets (`P.`): `idle(t)` (breathing and weight shift; add it to almost everything), `walk(t, speed, amp)`, `run(t, speed)`, `sit()` (for the V1 rig; use `P2.sit()` with char2), `cheer(t)`, `slump()`, `rub(t)` (scheming hand-rub), `holdOutR(a)`, `stopR()`, `pointR()`, `shrug()`, `thinkR()`, `drinkR(a)`.
Moving characters: animate `root.position` from time and pose with `P.walk(t, cadence, amp)`. For a stop, blend `amp` down to 0.

## 5. Faces
`ch.setFace(expr, lt, { look:[dx,dy], blink, talk })` accepts an `EXPR` name or a custom object `{ eyes, brow, mouth, blush, tears, sweat }`.
- Names: neutral, happy, smile, grin, smug, evil, worried, sad, devastated, cry, shock, dizzy, confused, drunk, love, starry, dollar, bliss, determined, angry, warm.
- `eyes` values: normal, wide, narrow, half, sad, closed, closedsad, happy, heart, star, spiral, x, dollar, odd.
- `mouth` values: flat, smile, frown, grin, teeth, smirk, smirk2, wavy, o, open, openfrown, openwavy.
- `brow`: −1.2 (angry) … +1.2 (sad or worried).

Blinks and eye darts happen automatically. Pass `look` to lock the gaze, or `blink: false` for closed-eye bliss shots that must not flicker. `talk: true` flaps the mouth. The face redraws only when its key changes, so call `setFace` every frame.

## 6. Props & textures
**`assets.js`** (general props from V1; the `tex.*` set is procedural):
- Textures: `tex.{carpet, felt, wood(c1,c2), planks, wallpaper, panel, tiles, reel, bill, chipFace(col), chipSide(col), clock, roulette, cityNight, daySky, building(seed,lit,col), gold, paycheck, vip, cardBack, exit, stars, note, note2, heart, sparkle, qmark, steak}`.
- Props: `chip, chipStack(parent, n, col, x,y,z, r, seed), CHIP_COLS, bill, cashStack, slotMachine({color,trim,label}) + setReel, stool, clockMesh(parent,x,y,z,r)` (`.set(hours)`), `cocktail, table, rouletteWheel, door, lamp, carpetFloor, wall, ceiling, ceilingLights, slotRow, officeSet, casinoSet, spritePool(parent, n, texture, size)` (pooled sprite planes for particles).

**`assets2.js`** (the detailed V2/V3 set):
- Textures `T2.{carpet, art(seed), marquee, glow, pool, ceil, panelWood, wallDark, plaster, layout, bjFelt, wheel, slotScreen(seed), bottles, tvRoulette, vip2, tablecloth, velvet, steak}`.
- Props:
  - `pendantLamp(parent,x,y,z)`, returning `{g, bulbM, under, pos}`
  - `ceilPanel`, `rouletteTable2(parent,x,z)` (`.update(t, speed)` spins the wheel and ball), `bjTable`, `chair2`
  - `slotCab`, `bar`, `plant2`, `speaker` (`.cones` pulse)
  - `flute`, `bill2`, `vipCard2`, `ladder`, `cardboard`, `plateDinner`, `cutlery`, `wineGlass`, `luxuryBed`
  - `halo(parent,x,y,z,size,col)` (a billboard glow), `pool(parent,x,y,z,r,col)` (a light pool on a surface), `sconce`

Pattern for new props: a `grp()` holding 5-40 primitives, one or two small canvas textures, gold or metal trims as thin boxes, and emissive bits (`unlit: true`) with a `halo` for anything that glows. Return handles for whatever animates.

## 7. hallSet(scene, opts): a complete interior
Options:
- `seed` (crowd variety), `crowd` (0..1, fraction of seats filled), `freeSeats: [indices]` (keep seats empty for your hero)
- `layout: [[x, z, 'r'|'b'], …]` (tables; `[]` for none), `walkers` (count, default 4), `paths`
- `windowsOpen` (daylight visible; default is covered), `hideHeroDealer`, `noDealers`, `w`, `d`

Seats are numbered 4 per table in layout order. With the default layout, table 4 is the roulette table at (0.5, 0.5) and its seats 16-19 sit at z = 1.45, x = 0 / 0.55 / 1.1 / 1.65.

Returns `h` with `{ g, tables[{t,x,z,k}], lamps, panels, slots, windows[{cover, closed}], npcs, dealers, seats, walkers, sconces }` and:
- `h.light(focusVec3, { warm 0..1, win 0..1, panels 0..1, nLamps, extra:{pos,col,range}, fogNear, fogFar })`, which lights the scene from the lamps nearest the focus point (call it every frame)
- `h.update(t)`, which animates the extras, wheels, LEDs, marquees and walkers

## 8. shotkit.js
`V(x,y,z)`, `wp(obj)` (world position), `base(fov, clear)`, `hallShot(hallOpts)`, `floaters(items, lt, t0, centre, { every, life, rad, rise, loop, cam, scale })`, `armProp(parent, skin, sleeve)` (returns `{g, hand, fingers}`), `smoke(parent, n)` (`.update(t, src, on)`), `halo`.

## 9. main.js render loop (for reference)
For each frame, `renderAt(t)`:
1. Finds the shot, builds it if it's new, and disposes the old one.
2. Calls `update` twice, so billboards see the final camera.
3. Handles whip pans (0.16 s either side of a cut) and motion blur, accumulating `blur` subframes over `shutter` seconds in a HalfFloat target.
4. Renders at 960×540, then scales up with dither and quantisation.
5. Draws the captions overlay.

The global fade-in (0.25 s) and fade-out (0.8 s) are automatic.
