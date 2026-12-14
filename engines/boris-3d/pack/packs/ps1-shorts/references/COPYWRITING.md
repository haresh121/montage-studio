# Copywriting: Reverse-Engineered Standard

Source: 83 measured reference shorts in this style (fast, bright PS1-style explainers), transcribed locally with whisper (`node tools/analyze-ref.mjs <folder-of-mp4s>` reproduces the method on any folder of videos). Our own first-draft (v1) scripts are the **bad example** throughout.

## 1. The numbers

| Metric | Reference (median, p10-p90) | Our v1 (7 videos) | Verdict |
|---|---|---|---|
| Duration | **34 s** (29-49) | 44-62 s | v1 too long by ~50% |
| Words | **115** (94-166) | 118-154 | similar word count… |
| Pace | **3.44 words/s** (2.99-3.78) | 2.42-2.72 | …but delivered 30% slower. Dead air, commas, ellipses. |
| First word | **0.04 s** | 0.27-0.4 s | v1 had a lead-in silence |
| Shots | **13** (6-20) | 8-13 | too few |
| Average shot length | **2.8 s** (1.9-5.0), median shot **2.3 s** | 4.0-7.7 s | 2-3× too slow |

## 2. Structure: one phenomenon, one causal chain

Every reference short is about **one** strange thing, told as a single cause-and-effect chain that ends in a payoff. It never covers a topic.

v1 did the opposite. "How CPUs work" crammed transistors, gates, adders, the clock, fetch-decode-execute, and cache into one script. That's a syllabus, not a story, and nothing can land when there are 7 claims in 45 s.

**Arc** (percent of runtime):
1. **0-10% HOOK**: the weirdest *concrete* image, stated as fact or as a hypothetical. No context, no intro, no topic name.
2. **10-30% SETUP**: who, what, and the stakes, as physical actions.
3. **~25-35% THE TURN**: "You see," (40 of 83 videos use exactly this pivot) plus the mechanism in plain words.
4. **35-85% ESCALATION**: "But…" / "So…" / "And…" chain (avg 0.9 "But" per script). Each sentence is a new visual.
5. **85-100% PAYOFF**: a twist, irony, one-line moral, or a **mid-sentence cutoff** that loops back to the start. **No outro, no summary, no call to action.**

## 3. Hook formulas (first sentence), by frequency

| Opener | Count | Pattern (paraphrased) |
|---|---|---|
| **"A man / A giant sunfish / An animator…"** | 16+3 | Anonymous protagonist caught mid-action. Name withheld (often never given). |
| **"If you…"** | 14 | Second-person hypothetical with an absurd physical premise, then an extreme consequence in the same sentence. |
| **"They would / They took…"** | 10 | Anonymous "they" performing a shocking procedure. The *why* is withheld until "You see". |
| **"He / She…"** | 10 | In-medias-res pronoun: the listener must keep watching to learn who. |
| **"When [creature] …"** | 7 | Behaviour-in-action ("When a dolphin finds X, it…"). |
| **"As [someone] was…"** | 7 | Progressive tense, an accident about to happen. |

Rules extracted:
- The hook is a **picture**, not a claim about importance. "Your CPU takes billions of steps every second" (v1) is a stat about importance. The reference would open on someone *doing* something with that CPU.
- **Withhold the name.** A short about a famous film can call it "a certain multi-million dollar movie" and never name it up front. The curiosity gap *is* the retention.
- **Consequence inside the first sentence** ("…you will lose your mind", "…you would instantly go blind").
- Never "In this video", "Today", "Did you know", "For decades…" (v1 scifi opener = banned).

## 4. Sentence-level craft
- **Every clause is a shot.** "He grabbed the ladder, climbed onto the roof, and dropped the phone…" is three visuals. v1 lines like "Two philosophies." or "That's a magic trick." have *nothing to film*.
- **Physical verbs**: yank, snap, bolt, rip, sprint, fuse, dangle, grind. Avoid abstract verbs (is, has, allows, enables).
- **Everyday-object scale comparisons**: DNA weighs "as much as an apple", "about a kiwi's worth". v1 used raw specs ("320 by 480 pixels", "33 megahertz") with no human scale.
- **Exact odd numbers** add credibility: 124 days, a 13-pound spike, $50,000, 0.91%. Round numbers feel made up.
- **One throwaway joke**, usually in the last third, in deadpan (e.g. a flat aside about toast always landing butter-side down). v1 had zero jokes.
- **Run-on momentum**: sentences chain with "and", "so", "but", "which". Short full stops are saved for punches. v1 used staccato fragments ("One CPU. 33 megahertz. 2 megabytes.") that TTS reads with dead pauses.
- **Second person** in the hypothetical format ("your eye", "your brain"). 16/83 put "you" in the first sentence. Otherwise tight third person.
- **Endings**: irony (the hero ends up exactly where he started), a one-line moral about the viewer, or a hard cutoff mid-word ("…trigger a new-").

## 5. What was wrong with v1 (line-by-line diagnosis)
| v1 line | Problem | Reference-style fix direction |
|---|---|---|
| "It's 1995. You've got the hottest console on the planet, and a deadline." | Setup without a picture of a problem, and no stakes | Open on the failure: a developer watching walls flicker through each other hours before launch |
| "One CPU, at 33 megahertz. 2 megabytes of RAM." | Spec list, nothing happens | Scale it to something visible: the whole machine had less memory than one phone photo |
| "Two philosophies. Apple built one phone…" | Abstract nouns, nothing to film | A person doing something they can't do on one phone but can on the other |
| "That's not just a game. That's a magic trick." | Platitude outro | End on an irony or a cutoff |
| "Switches, a clock, and a loop. That's a CPU." | Summary outro | Payoff inside the story |
| "For decades, science fiction promised us…" | Topic intro | Open on the uncanny moment itself |

## 6. Production checklist for every script (`tools/lint-script.mjs` enforces the numbers)
- [ ] 90-135 words. Target runtime 30-40 s at 3.4 words/s.
- [ ] First sentence contains a concrete visual AND a consequence. Starts with one of: If you / A [person] / They / He / She / When / As.
- [ ] No banned openers ("Did you know", "In this video", "Today", "For decades", "Ever wondered").
- [ ] Exactly one subject. One causal chain. At most 3 numbers, each with a human-scale comparison.
- [ ] A turn ("You see," / "See," / "But") in the first 35%.
- [ ] ≥ 1 deadpan joke in the last 40%.
- [ ] No summary outro. Ends on irony, a moral about the viewer, or a cutoff.
- [ ] Every sentence can be filmed. Mark each clause with the shot it becomes.
- [ ] Fact-check pass: every factual claim has a source note in `script.md` (double-check step, separate from writing).

## 7. TTS delivery
- Reference narration is fast and slightly breathless (3.4 words/s). Most TTS tools have a speed control. Use **1.2-1.25x**, and write with commas only where a breath is natural.
- Zero lead-in: trim the VO so the first word lands at < 0.1 s (`ingest-vo --lead 0.02`).
