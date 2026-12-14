# Real-World Measurements (placement reference)

All scene building uses real dimensions in metres. Sources: ANSI/BIFMA furniture standards, US residential building code norms, and standard anthropometric tables (50th-percentile adult). Where a builder deviates, it must say so in a comment.

## People (adult, 50th percentile, blended)
| Dimension | m |
|---|---|
| Stature | 1.75 (female cast 1.63 via `build`) |
| Eye height standing | 1.63 |
| Shoulder height | 1.44 |
| Elbow height standing | 1.08 |
| Hip joint | 0.92 |
| Knee | 0.50 |
| Seated eye height (on 0.45 seat) | 1.20 |
| Shoulder breadth | 0.42 |
| Head height (chin to crown) | 0.23 |
| Upper arm / forearm / hand | 0.30 / 0.26 / 0.19 |
| Thigh / shin | 0.44 / 0.42 |

## Furniture & fixtures
| Item | Height | Other |
|---|---|---|
| Dining/desk table top | 0.74-0.76 | desk depth 0.6-0.75 |
| Kitchen counter | 0.90 | depth 0.60 |
| Bar counter | 1.05 | |
| Chair seat | 0.45 | seat depth 0.42 |
| Sofa seat | 0.42 | depth 0.9 |
| Bed top (mattress) | 0.55-0.6 | single 0.99 x 1.9, queen 1.52 x 2.03 |
| Door | 2.03 x 0.91 | handle at 0.95-1.0 |
| Window sill | 0.9 | head 2.1 |
| Ceiling | 2.44-2.7 residential, 3.0+ commercial | |
| Light switch | 1.2 | |
| Kitchen wall cabinet bottom | 1.37 | |
| CRT TV 20" | 0.5 w x 0.45 h x 0.48 d | |
| Monitor top at eye level seated | 1.2 | |
| Laptop | 0.33 x 0.23 x 0.02 | |
| Smartphone | 0.072 x 0.15 x 0.008 | |

## Streets & vehicles
| Item | Dimension |
|---|---|
| Lane width | 3.5-3.7 |
| Sidewalk | 1.5-2.5 wide, curb 0.15 high |
| Sedan | 4.6 L x 1.8 W x 1.45 H, wheel Ø 0.65 |
| Pickup | 5.3 x 2.0 x 1.9 |
| Streetlight | 8-10 m (residential 6) |
| Stop sign | 0.75 octagon, bottom at 2.1 |
| Storey height | 3.0 (residential 2.7) |
| Airliner (A320) | 37.6 L, wingspan 35.8, cockpit window sill ~ 3.5 above ground |

## Camera reference
- Eye-level human shot: camera y = 1.6 (standing) / 1.2 (seated)
- Close-up of a face: distance ≈ 0.55 m at 40° vertical FOV (face ≈ 45% of frame height)
- Full body in 9:16: distance ≈ 3.2 m at 45° vFOV
- `frameFor(obj, 'CU'|'MCU'|'MS'|'FS'|'WS')` in `engine/core/frame.js` computes these from the object's true bounding box.
