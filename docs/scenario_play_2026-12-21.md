# Scenarios played by me (21 Dec 2026, night, offline)

`terraria/core/scenario.py` (commit f6d3ec6, built by an agent to my contract): the real loop as my body on the simulated world; I get a frozen look, state purpose and expectation, give a task, stances and orders, the world runs, I judge my own expectation hit or miss. Underground and at night only what is lit is shown. The world is L0-L2 put together plus 14 unmeasured placeholders (zombies, arrivals, light radius): **results compare my options with each other; they predict nothing about the real game.** L2 itself is not validated (held-out 5 of 6, n too small).

## 1. `cave_walk`, seed 11: reached, but FAILED on life (played 03:44-03:52)
Purpose: be 10 tiles inside a cave whose side I am not told. Pass: at most 120 s and at most 20 life lost.
Result: inside at **63.9 s**, **35 life lost**, 6 runs, 42 key changes, my expectations hit 2 of 6.

| Run | What I meant | What I expected | What came | Verdict |
|---|---|---|---|---|
| 1 | east first, 30 tiles, look | within 6 s, no hit | 6.5 s, no hit | miss (time) |
| 2 | finish the east side, 60 tiles | a cave or a slime in view by 93 tiles | no cave east (my two looks covered +3 to +126) | miss |
| 3 | back west 146 tiles | 28-32 s, a slime met, a hit freezes me | hit at 131 tiles, frozen | hit |
| 4 | on past slime 2 (12 tiles ahead in a dip), sword ahead | 25 tiles in 7 s, at most one more hit | **3 hits, 30 life, in 6 s**; the "hits" rule froze me | miss |
| 5 | one change: walk on, no standing fight, sword toward the slime behind | 30 tiles in 7 s, no hit | 7.2 s, no hit | miss (time by 0.2 s) |
| 6 | into the mouth, light pulses | 16 tiles in 5 s, inside, no hit | 4.0 s, purpose met | hit |

What I take from my own play:
- **The side was a coin toss and cost 20 s.** Nothing in the first look favoured a side. One leg to each side's nearest possible place (50 tiles) before committing would have cost about as much; the cheap improvement is not in the choice but in the legs: I stood 1 s after every task (the loop waits for "idle") and looked 3 times where once would do.
- **My times over stepped ground were too hopeful three times** (said 7.7 tiles/s flat, got 4.6-5.4). Planning number for rolling ground: 4.2-5.
- **Run 4 is the failure:** I saw the slime 12 tiles ahead in a dip and walked into it. After each hit the walk backs off and stands 2.5 s; my sword was fixed west while the slime ended east of me. One cause named, one change made (run 5: walk on, sword toward it): no further hit.
- The new **"hits" rule fired as built** (3 hits in 6 s) and gave me the look in which I saw the cause. Without it the order "carry on" would have gone on.

## Experiment from it: what to do about a slime on the way (simulation, 30 seeds each)
Flat ground, one slime 12 tiles ahead, goal 52 tiles on (no slime: 7.6 s):
| Way | Arrived | Median s | Life lost (mean / worst) | Hits (mean) |
|---|---|---|---|---|
| walk, sword ahead, stand 2.5 s after a hit (the unit's default) | 30/30 | 7.6 | 3.1 / 24 | 0.33 |
| walk, sword ahead, walk on after a hit | 30/30 | 7.6 | 3.0 / 26 | 0.33 |
| walk on, no sword | 14/30 | 9.7 | 24.9 / 40 | 2.47 |
| stand after a hit, no sword | 10/30 | 12.1 | 27.5 / 40 | 2.63 |

Rolling ground with two slimes (the cave-walk worlds, heading to the true side):
| Way | Arrived | Median s | Life lost (mean / worst) | Hits (mean) |
|---|---|---|---|---|
| walk on, sword ahead | 30/30 | 20.2 | 17.1 / 52 | 1.97 |
| stop when a slime is seen within 10 tiles ahead, sword toward it, let it come (8 s at most), then on | 26/30 | 38.3 | 9.2 / 34 | 1.03 |

Reading: the sword pointing at the slime is worth far more than standing versus walking on (0.33 against 2.5 hits). On flat ground the walk-through is nearly free. On rolling ground a slime costs about one hit however I pass it; stopping to let it come halves the life lost and doubles the time, and 4 of 30 times I never got on (the slime did not come, or another arrived). The player's own first slime fight on flat ground: stood still, use held, 4.2 s, no hit (n 1). So: **on flat ground walk through with the sword ahead; with a step or a dip between us, stop where the ground is flat and let it come, but with a time limit.** Whether a step or dip lies between us is in the look; the loop cannot decide this today because its enemy reading is unknown: it is the mind's choice at the look.
