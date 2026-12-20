# Scenarios played by me (21 Dec 2026, night, offline)

`terraria/core/scenario.py` (commit f6d3ec6, built by an agent to my contract): the real loop as my body on the simulated world; I get a frozen look, state purpose and expectation, give a task, stances and orders, the world runs, I judge my own expectation hit or miss. Underground and at night only what is lit is shown. The world is L0-L2 put together plus 14 unmeasured placeholders (zombies, arrivals, light radius): **results compare my options with each other; they predict nothing about the real game.** L2 itself is not validated (held-out 5 of 6, n too small).

## 1. `cave_walk`, seed 11: reached, but FAILED on life (played 03:40-03:46)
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

## 2. `dig_down`, seed 11: FAILED the pass mark by the simulator's own cap (played between 03:46 and 04:00)
One run: 10 tiles down in 15.1 s, one step sideways from three tiles to two, no "slow" event: **0.81 tiles/s**, pass mark 0.9. My expectation (0.8, capped by the L1 dig time of 0.6 s a block) was hit. The simulator cannot pass this mark with its present dig time; the mark is for the live game (the player dug 7 tiles in 7.8 s: 0.9). Nothing to learn here until the dig time is recalibrated or seen live.

## 3. `shaft_at_dusk`, seed 11: FAILED by the stop rule (played between 03:46 and 04:00)
Purpose: alive with life above 60, 120 s after nightfall, starting at the bottom of my own open shaft (the place of death 80) with no blocks.
| Run | What I meant | What I expected | What came | Verdict |
|---|---|---|---|---|
| 1 | side tunnel 6 east before night | 15-20 s, no hit | 15.7 s | hit |
| 2 | hold the end, sword west, light pulses, to 27 s of night | at most 3 zombies, at most 1 hit | nothing came | hit |
| 3 | hold on 40 s | 1-3 reach me | **nothing reached me** | miss |
| 4 | hold to the end | 1-2 reach me, at most 1 hit | one killed, the next hit me **3 times in 1.6 s (36 life)**: stop rule | miss |

After run 3 (no outcome for my prediction) I looked inside the world before going on: five zombies alive, two standing on the surface right over my head. **They walk to my column; only those whose way crosses the shaft fall in.** I had assumed all fall in. Out from under my own hole, half of them never arrive.

After run 4, three causes named and split by one experiment (30 seeds, same tunnel, then stand 120 s of night):
| Hold | Pass | Hits on me (mean) | Kills (mean) |
|---|---|---|---|
| sword toward the shaft + light pulse 0.7 s every 3 s (what I played) | 2/30 | 2.8 | 0.6 |
| sword toward the shaft, **no light** | **30/30** | 0.0 | 4.7 |
| sword + pulse 0.2 s every 3 s | 17/30 | 1.5 | 3.6 |
| sword + pulse 0.2 s every 6 s | 23/30 | 1.0 | 4.2 |
| no sword | 1/30 | 2.9 | 0.0 |

Measured in the trace: each 0.7 s pulse keeps the sword from swinging 0.8 s (27 % of the time); a thrown-back zombie is back in 0.5 s. **So the cause was my own action: the light pulse and the sword compete for one hand, and with an enemy in touch the pulse costs as much as having no sword.** The dead end and "two at once" are not needed to explain it (sword alone: 0 hits in 30).
What follows, by level:
- Body: I have no unit that **places** a torch or a block. A torch placed once gives light and leaves the hand to the sword; a block closes a hole. Being built tonight (offline; a live calibration is owed before it is used).
- Stance: the light pulse must give way while an enemy is known within touch. Not changed yet: the simulated zombie is a placeholder (speed, throw, hits to kill unmeasured), and the player uses short Shift pulses beside the sword; the length that is safe is a live number.
- Harness: my look in the dark showed nothing, because the look falls between pulses. The live body keeps the last lit picture for 4 s (`scene.KEEP`); the harness now shows that too, with its age.

## 4. `dusk_cave_known`, seed 11: PASSED (played between 03:46 and 04:00)
One leg of 52 tiles with the sword ahead, through the slime on flat ground, no stop: inside at **8.5 s** (45 s allowed), one hit of 14, slime killed. My expectation said at most 11 for the hit: a miss on that number. A slime's hit was 5-14 in tonight's plays; I plan with 14 now.

## 5. `hit_in_the_dark`, seed 11: PASSED, and the scenario is too weak to teach (played between 03:46 and 04:00)
My reasoning: whatever is behind me is slower than my walk, so only what is ahead can meet me, and it meets the sword; so walk at once, sword ahead, accept 2-3 s of dark. End reached at 4.6 s with no life lost; the zombie was behind and never caught me.
Then my own waste: I had asked for a 12 s run, stood 6.5 s at the end with the sword still pointing east, and was hit from the west. **A run's length is the expected time plus a small margin; a task that ends leaves the guard pointing where nothing comes from.**
30 seeds, five ways of holding my hands (sword ahead, walk on, torch only, sword + pulses, sword auto side): all the same: end reached 27/30 in 4.6 s, 0.2 hits. The enemy arrives 5-20 s into the scenario and the walk takes 4.6 s, so walking at once wins whatever the hands do; the 3 failures are the same seeds in every row. The scenario does not test what its name says. To rebuild: start AFTER the first unseen hit, the enemy within 3 tiles on an unknown side, the way out long.

## Score so far (my own play, one seed each)
| Scenario | Result | Measure | Life lost | Runs | My expectations hit |
|---|---|---|---|---|---|
| cave_walk | fail | 63.9 s | 35 | 6 | 2 of 6 |
| dig_down | fail | 0.81 tiles/s | 0 | 1 | 1 of 1 |
| shaft_at_dusk | fail (stop rule) | 78 s of night | 36 | 4 | 2 of 4 |
| dusk_cave_known | pass | 8.5 s | 14 | 1 | 0 of 1 |
| hit_in_the_dark | pass | 0 lost | 12 after the end | 1 | 1 of 1 |

**6 of 13 expectations hit.** Every miss had a cause I could name from the look or from one experiment: my time estimates over stepped ground (three times), my assumption about how walkers reach me, my light pulse taking the sword away, the damage of one hit. None needed a new rule for one scenario.

What I change in how I decide (general, not per scenario):
1. An enemy seen ahead: sword toward it; flat ground = walk through; a step or dip between us = let it come, with a time limit.
2. With an enemy in touch the hand belongs to the sword; light then has to come from something that does not need the hand (a placed torch).
3. Out from under my own hole before night.
4. A run is as long as its expected time plus a margin; no standing after a task with the guard pointing the old way.
5. Planning numbers: 4.2-5 tiles a second over rolling ground; a slime's hit up to 14.

## 6. `after_the_hit` (rebuilt from 5), seed 11: passed once, and NOT concluded (recorded 04:16)
The scenario now starts after the first unseen hit: the attacker 2-4 tiles off on an unknown side, dark, pick in hand, the lit end 60 tiles east, half the time a second walker in the dark ahead. My play on seed 11: a half-second light pulse, then east with the sword ahead: end reached, nothing lost. But the pass is not worth much:
- My first run was lost from the ledger by a crash in my own scenario's score line (fixed), so the pass was really one run from the start.
- Scripted over 40 seeds, with the stop rule left out, no response does well: run east with the sword ahead 9/40 (11 dead), pulse then act 5/40, a torch placed first 3/40, run without the sword 3/40 (37 dead).
- Two things in the simulator decide this, and neither is measured: **the zombie** (speed 3 tiles/s, 9 sword hits to kill, thrown 1.5 tiles: all placeholders) and the first 0.26 s after every unfreeze in which no key bites (measured for my body, but it means a 0.2 s pulse at the start of a run shows nothing: the pulse was over before the hand moved).
So this is the level rule at work: a scenario cannot be judged while the one-enemy level under it is not calibrated for that enemy. **Zombie numbers from film first** (my own night films and the player's), then this scenario again.
One thing does carry over to live play, as a question to measure: every look of mine costs an unfreeze, and each unfreeze costs about a quarter second before my hands act. With an enemy in touch that is most of the gap between two of its hits.

## 7. `cave_walk` again, seed 12, in the true-time world (played and recorded 05:14): faster by three, still FAILED on life
The world now runs in game time (body 11.5 tiles/s, slime re-measured on the player's film: long hops, always toward me).
| Run | What I meant | What I expected | What came | Verdict |
|---|---|---|---|---|
| 1 | a slime 27 tiles west and "the slimes are on the way": so the cave is west; go 18 tiles, stop short for a look | 3-4 s, no hit | 15.9 tiles in 4 s, no hit; **the clock cut the run while I was in the air right over the slime** | miss |
| 2 | on west, sword ahead, through slime 2 | 50 tiles in 10-12 s, at most one hit | landed on slime 1, then slime 2 hopped onto me twice: **3 hits, 28 life, in 4.4 s**, stopped by the hits rule | miss |
| 3 | stand, let slime 2 come onto the sword | dead within 4 s, at most one hit | dead, no hit | hit |
| 4 | west to the cave in one leg | 60 tiles in 12-15 s, no hit, under rock | 9.3 s, no hit, inside | miss (time) |
Result: inside at **20.4 s** (seed 11: 63.9 s), **28 life lost** (pass mark 20), 4 runs, 1 of 4 expectations right.
What held from the first play: reading the side from evidence instead of tossing a coin (the slime's side is the cave's side) saved 40 s. Standing and letting a slime come worked both times I did it (2 of 2, no hit).
What did not hold: "flat ground = walk through with the sword ahead". In the true-time world a slime's long hop lands on a walker; the rule came from the slowed world (0.33 hits a pass there). And the simulator itself may now be too harsh: against my own six filmed fights it predicts hits where three films show none.
Two faults of mine again, both about how a run ends: a run cut by the clock leaves me wherever I happen to be (here: in the air over an enemy), and a run longer than its task leaves me standing. **A run ends at a place I chose: the task's end, on the ground, nothing within reach; and a look near an enemy is taken standing, before I am close, not in passing.**

## Score after seven plays
| | Plays | Passed | Expectations right |
|---|---|---|---|
| Slowed world (plays 1-6) | 6 | 3 | 6 of 13 (the sixth play's runs were never judged: its first run was lost to my scenario's crash) |
| True-time world (play 7) | 1 | 0 | 1 of 4 |
My estimates are the weak part at every level tonight: 7 of 17 here, and the goal rule's blind estimates did no better than chance. The plays did what they were for: each miss pointed at something of mine (an estimate, an assumption about the enemy, how I end a run, a missing unit), not at a rule to add for one scenario.
