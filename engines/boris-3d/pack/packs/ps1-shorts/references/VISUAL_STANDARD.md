# Visual Standard: Measured from Reference Shorts

Method: shot-boundary detection (ffmpeg scene score > 0.28) on all 83 shorts gives per-video `cuts.json` plus a numbered mid-shot contact sheet per video (`sheet.png`, labelled with index and shot length). Frame strips at 5 fps show in-shot motion. Our v1 renders are the bad example.

## 1. Editing
| | Reference | v1 | Rule for v2 |
|---|---|---|---|
| Median shot | **2.3 s** | 4-7 s | Cut on every clause/phrase boundary. 1.0-3.0 s typical, 0.4-1.0 s for punch words ("but", "boom"). |
| Transition | **Hard cuts.** A match-dissolve only when the *same framing* changes state (clothes swap to a prison jumpsuit on "ticket to jail"). A rare 2-3 frame white flash on impacts. | 3-frame black dip on every cut plus fades | Remove the black dips. Hard cut by default. `dissolve` and `flash` are explicit, rare, and motivated. |
| First frame | Action already in progress at 0.0 s | Fade-in from black | No fade-in. Frame 1 is a composed, busy image. |
| Last frame | Ends on a cut or mid-sentence | Fade to black | No fade-out. |

## 2. Camera
- **Mostly locked-off or slow drift.** The motion comes from the *characters*, not the camera. When the camera does move it's purposeful and quick: a pan following a lunge, a push onto a face, or a rotation (upside-down world).
- **Subject-dominant framing**: the subject fills 40-80% of the frame. Faces in close-up fill the width. A wide shot is used for at most one establishing beat.
- **Expressive angles**: worm's-eye on legs, top-down on a sprawled body, extreme close-up on a single eye, dutch tilt for disorientation, **POV first-person hands** (pointing, holding the object). POV appears in ~40% of videos.
- The camera never shows empty space "for atmosphere". Every frame answers "what is the narrator saying right now?"

## 3. Lighting & grade
- **Bright, flat, readable.** Daylight exteriors with blue sky and clouds, evenly lit interiors (wallpaper, furniture, props everywhere). Night scenes are still readable (lit windows, blue sky tint).
- Saturated primaries, near-white skin highlights, very little vignette, no heavy grain, no crushed blacks.
- v1 was dark, moody, foggy and heavily vignetted. It reads as "creepy PS1 horror", not "fun explainer". **v2: keep the PS1 signature (vertex wobble, affine warp, low-poly, low-res textures) but light for clarity.** Bloom ≤ 0.3, vignette ≤ 0.2, grain ≤ 0.015, dither 0.5.

## 4. Characters
- A **recurring everyman** protagonist (ours: `CAST.hero`, a denim jacket over a white tee, an original design).
- Realistic-ish proportions, photo-like skin and clothes textures, **exaggerated facial expressions** (scream, shock, dead-eyed), and full-body acting poses (lunge, fall, point, shrug).
- Crowd and extras: doctors, cops, pilots, kids, all with role-defining costumes (orange jumpsuit, white coat, pilot epaulettes).
- Characters interact with **iconic props**: paperclip, laser pointer, lettuce tubs, signs with readable text.

## 5. Explanation devices (the "motion graphics")
1. **Micro-world inserts**: the camera "zooms into" skin to show atoms/cells as coloured clusters over a desaturated background.
2. **Concept voids**: a single object (brain, eyeball, note saying "IM RICH") floats over an **animated liquid-noise background** (red flesh, green, purple, blue water). Used for inner/abstract states.
3. **Big number/word overlays**: chunky 3D-looking outlined text for the key number ("124 days" in green).
4. **Counters**: "1/14" progress under the caption for list stories.
5. **Diegetic text props**: signs, contracts, notes with hand-written text. Always readable at phone size.
6. **Literal gags**: "free ticket to jail" shows an actual ticket; a plane "looking for a parking spot" shows a plane nosing down.

## 6. Captions
- **Small** (~2.7% of frame width cap-height), **yellow** (#ffe600-ish), **lowercase**, 1-4 words, thin black outline, **centred at ~0.67 frame height**, one phrase at a time, synced to speech. No box, no karaoke highlight.
- v1 used big 26px VT323 with a black box and per-word highlighting. It was heavier than the image and competed with it.
- Branding: a channel logo pops up once around 25-30% of runtime for ~2 s, wobbling. (We have no channel name yet, so skip until there's a brand.)

## 7. Asset placement & measurements
- Props sit at real heights: counters 0.9 m, tables 0.75 m, door handles 1.0 m, eye line 1.6 m. Characters 1.75 m. See `docs/MEASUREMENTS.md`.
- Scenes are **dressed**: walls have wallpaper, trim and pictures; rooms have furniture on every wall; streets have buildings, poles, and parked cars. v1 had big empty dark rooms (the phones museum, the tube void).

## 8. Checklist per shot (enforced in `E.beat()` + QA)
- [ ] Anchored to the exact VO phrase it illustrates (cut lands on that word ±2 frames).
- [ ] Literal: the frame shows the noun/verb being spoken.
- [ ] Subject fills ≥ 25% of the frame (auto-framing via `frameFor()`).
- [ ] Something moves (character pose change, prop action, or a camera push). No dead frames.
- [ ] Readable at phone size: a text prop is ≥ 3% of frame height.
