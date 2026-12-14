# Worked example: a casino explainer (V3, 89 s, 37 shots)

A complete film built with this skill. Read it to see how the patterns look in context:
- `sc_a.js` covers 0-38 s. The office set (`officeV2`), a lit cigar with `smoke()` and an `armProp` hand, the hall in daylight, the worker on the ladder, windows being blocked out, a **procedural DFS maze** made of roulette tables, the dizzy orbit with a motion-blur ramp, a top-down POV insert, the chip-stack close-up with `dynSign` and `floaters`, the free-drink scene, the drunk close-up with a meter, the light switch, speakers, and the warm-light wide.
- `sc_b.js` covers 38-89 s. Losing and running for the exit (whip pans), the boss blocking the door and handing over the VIP card, the golden card close-up, the premium dinner scene, the top-down plate, the luxury suite, the flying-chips paycheck, the "LOSING → EARNING" flip with a points counter, the high roller's chips being swept (blur), the slump, host and boss, the tiny refund insert, the crying-but-smiling close-up, the boss close-up with floating numbers, the happy casino, and the over-the-shoulder ending.
- `scenes.js` combines the two files and sets `DURATION`.

To run it: create a project with `new_project.mjs`, copy these three files over the template's `scenes.js`, and supply a narration with matching timing as `audio.wav` / `words_clean.json`. For a new story, copy individual shot patterns instead.

Timing pattern used throughout: each shot's `start` is the first word of its beat minus about 0.05 s. Inside a shot, events key off local time in seconds, read from the `word@time` list printed by `whisper_to_words.mjs` (e.g. a card appears at `lt > 1.95` because "hand" is spoken 1.95 s into the shot).
