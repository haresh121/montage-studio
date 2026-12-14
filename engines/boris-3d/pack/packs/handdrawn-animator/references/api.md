# Drawing API (`scripts/lib.js`)

All coordinates are in the 1920×1080 logical canvas. `ctx` is the scene layer passed to `draw(ctx, t)`.
Get everything with `const L = require(process.env.ANIM_LIB)`.

## Timing & easing
| fn | use |
|---|---|
| `appear(t, t0, dur=.6)` | 0→1 ramp starting at `t0`; the main sync tool |
| `ease`, `easeOut`, `easeBack` | curves; `easeBack` overshoots (pop-in) |
| `clamp`, `lerp` | usual |
| `fadeOut(t, t1, d)` *(scene helper)* | 1→0 ending at `t1` |
| `T(/regex/, after)` *(scene helper)* | time of the first matching spoken word after `after` |

## Randomness (deterministic)
- `rng(seed)`: seeded PRNG; build random layouts once at module load.
- `nz(x, seed, boil=L.S.boil)`: smooth 1-D noise. Pass `0` as the 3rd argument for noise that does not boil.
- `L.S.boil` changes every 3 frames: ink "boils" at 10 fps like hand-drawn animation. `L.S.frame` is the frame number.

## Geometry → point arrays
`circlePts(cx,cy,r,n,a0,ry)`, `rectPts(x,y,w,h)`, `roundRectPts(x,y,w,h,r)`, `polyPts(cx,cy,r,n)`, `starPts(cx,cy,r,r2,n)`,
`arcPts(cx,cy,r,a0,a1)`, `bezPts(p0,p1,p2)`, `spiralPts(cx,cy,r0,r1,turns)`, `xform(pts,x,y,scale,rot)`.

## Ink
- `stroke(ctx, pts, {w, col, prog, amp, seed, passes, closed, alpha})`: wobbly line; `prog` 0..1 draws it on.
- `wash(ctx, pts, col, {alpha, seed, amp})`: watercolor fill (plus hatch/stipple texture in the illustrated style).
- `hatch(ctx, pts, {gap, ang, prog, alpha})`: pencil hatching clipped to a shape.
- `arrow(ctx, a, b, {prog, bow, head, w, col})`, `underline(ctx, x0, x1, y)`, `scribbleOut(ctx, x0, y0, x1, y1, {prog})`
- `dots(ctx, x, y, r, col, alpha)`, `shadow(ctx, pts)` (illustrated only)

## Text
`hand(ctx, str, x, y, size, {prog, col, align, font:'Ink'|'Print'|'PrintB', rot, alpha, wobble})`: handwritten text that writes on letter by letter.
`measure(ctx, str, size, font)` returns its width. Avoid unicode sub- and superscripts, since the fonts lack them.

## Icons
`icon(ctx, name, x, y, size, prog, {seed, pop, alpha, w}, ...extra)` draws stroke by stroke with a pop.
Names: `star snowflake planet person galaxy hotdog lego brickwork ball atom ant neuron brain bulb gear magnifier can laptop book drop flask ruler eye sprout flag shovel heart cloud hammer scroll`.
Some take extras: `lego(col)`, `ball(col,label)`, `ant(rot)`, `gear(rot,teeth,col)`, `eye(open,[lookX,lookY])`, `sprout(growth)`, `flag(col)`, `book(col)`.
Custom icons: build `[{p: pts, fill, fa, w, col, closed, noStroke}]` and call `drawStrokes(ctx, strokes, prog, opts)`.

## Colors
`L.PAL`: `coral teal ochre sage blue plum rose sky sand` plus `ink` and `paper`. Use `L.S.ink` (not a literal) for line color so it adapts to dark backgrounds.


## Scene contract
```js
const SCENES = [];
const scene = (a, b, draw) => SCENES.push({ a, b, draw });   // a,b seconds; draw(ctx, t) with absolute t
// ...scenes...
SCENES.sort((x, y) => x.a - y.a);
for (let i = 0; i < SCENES.length - 1; i++) SCENES[i].b = SCENES[i + 1].a;   // back-to-back, renderer crossfades
module.exports = { SCENES, WORDS, T, KIND /*optional*/, DURATION /*optional*/ };
```
