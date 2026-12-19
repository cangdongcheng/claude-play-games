# System evaluation and redesign, 20 Dec 2026

The player, after the second live session with Claude 4: "you did worse, evaluate and analyze again about system design. I think
you need to revise everything." This is that evaluation. It is about the design, not about single bugs.

## 1. Verdict

The system is built the wrong way round. Most of it is a practice world and the machinery to score it; the part that touches the
real game is thin, duplicated and unmeasured. Each revision so far added rules on top of that. Patching it again will not work.
The core has to be rebuilt small, around the real game, with one program in control and every action judged by its outcome.

## 2. The evidence

| Measure | Number |
|---|---|
| Work so far | 4.5 days, 253 commits, about 15,000 lines of Python (83 files in `limbs/`, 76 above it, 50 retired), 30 documents |
| Deaths | 69 (Claude Two 30, Claude 3 6, Claude 4 2 in about an hour of live play) |
| The player, same game, new character | Eye of Cthulhu in 2 h 10 min |
| Claude 4 so far | a workbench, torches, a wooden sword, 492 tiles walked; no cave entered by choice, no heart |
| Bench claim for the cave explorer | stuck 61 % -> 33 %, 0.42 hearts per 10 minutes, 11 % died (36 practice caves) |
| The same explorer live | 5 runs: 4 ended in a stall within 10-152 s, the fifth I stopped after 2 minutes of edge stops and a carve into a hill; 0 hearts |
| Programs that can press keys in one live session | 5: `play.py` (the body), `day.py`, `sentinel.py`, `trek.py`, my hand scripts; they agree through files (`sentinel.flag`, `hands.busy`, `trek.stop`) |
| Readers for the same fact | life: 3 (they disagreed tonight); enemies: 4; choosing a bar slot: 3 ways (keys, wheel, click) |
| Switches in the body's code | 31 environment switches |
| Reflections with a "what changes" list | 5 (16, 17, 18, 19, 20 Dec); "light first", "sense before acting", "check before saying" appear in 3 or more of them |
| Tonight's intended outcomes | crossings of my shaft 0/4, walks that reached new land 1/5, pull-outs 0/1, statements to the player that were true 0/3 |

The player's own hands, from their Eye-run key log (`player_08.jsonl`, 120 minutes):

| | The player | Me |
|---|---|---|
| Key presses a minute, all keys | 66 | not measured for the body (a fault in itself); the plain walker 6-17 |
| Tool changes by number key | about 30 in 2 hours | 16-34 a minute in the live chop tests; sword, torch, dirt, pickaxe within 2 minutes in the body |
| How tools change | Shift held (auto-select) 14 % of the time, 2.5 presses a minute; smart cursor toggled 0.2 times a minute | every tick, by whichever rule spoke last |
| Walk keys | held 42 % of the time, median hold 0.45 s | stop, nudge, look, nudge |

## 3. The design faults

**F1. Simulator first, game second.** `world.py`, `fightsim.py`, `danger_sim.py`, `scenarios.py`, `forward.py`, `bench.py`, `exam.py`,
`judge.py` exist to make and score a practice world. That world hands the body exact positions, tiles and enemies, in daylight,
with no misread, no menu, no focus, no night. So benches went up on numbers only the simulator can make, and the first live
minute broke on things it does not contain (the bar reader, the life reader, darkness, key focus, menus that do not pause).
A bench gain has never yet been shown to predict a live gain.

**F2. No single agent.** Five programs with separate eyes and hands took turns at the keys tonight. None holds the whole state
(life, place, time of day, goal). The sentinel fought while the walker stood; I ran hand scripts while both waited. Three life
readers gave 3 %, 3 % and "full" and nothing decided between them.

**F3. I am in the control loop, at 10-15 seconds a look.** The design said the planner is called rarely. In fact something stalls
about every 30 seconds, and then I become the low-level controller: I look every 10-15 s, write a script on the spot and run it
among enemies. Both deaths tonight happened inside those gaps. A real-time game cannot be steered by a brain that slow; all
real-time skill has to live in one program, and I should only choose goals and study the results afterwards.

**F4. Perception is the weakest layer and has no test.** Every reader was thresholded by hand on a few pictures. There is no set
of real, labelled frames, so no reader has a known error rate, and none can say "I do not know". The player's 2-hour film and my
own live films hold thousands of real frames; they are not used to test a single reader.

**F5. Actions are chosen per tick by many rules, not as commitments.** Edge guard, creep, lamp, tool choice and the fighter each
decide every moment. Nobody holds "walk east until X". The player's log shows the opposite: long holds, one tool, tools changed
by the game's own auto-select.

**F6. Skills are written as mechanisms, with no stated outcome.** Nothing records "this was meant to achieve X; did it?", so there
is no hit rate, nothing to say which parts work, and nothing that makes an unnecessary action cost anything.

**F7. Lessons live in prose.** Five reflections promised the same things. A lesson that is not a check in the program (a gate
that refuses to start, an invariant that stops a run) does not hold under pressure. Tonight I broke three rules I had written.

**F8. No ladder.** I went from practice caves straight to the whole game at night. There is no list of live abilities, each
proven by day in a safe place before it is combined with others ("walk 200 tiles without stopping", "kill a slime", "cross a
gap", "light a dark place", "get out alive").

**F9. The wrong measure.** Hearts per 10 minutes in practice caves. The real measures are live: the player's state goals on the
way to the Eye, hit rate per intended outcome, and actions spent per outcome.

## 4. What is worth keeping

The ground and light reader, the bar reader (after tonight's fix), the map (`atlas.py`), `gamepad.py`, `freeze.py`, the film
study of the player's run, the death log, the live ledger. The rest of the body, the skills stack and most of the practice world
are retired to a folder, as a quarry, not a base.

## 5. The redesign

**Principles**

1. Live first. The real game by day, in the test world, is the test bed. The simulator only replays situations recorded live.
2. One program holds the keys and one state. No second program, no hand scripts during play.
3. One intention at a time: a small set of verbs, each a commitment with a stated outcome, a time budget and an end.
4. Every verb call is logged: meant, got, time, keys pressed. Hit rate and keys per outcome are the scores; unnecessary actions
   cost in every choice.
5. A reader has a measured error on real frames and may answer "unknown". Unknown or disagreeing senses mean: get light, look, or
   stand by; never guess.
6. I choose goals at verb boundaries and analyse afterwards. I do not steer.
7. A lesson becomes a check in the program or it is not counted as learned.

**Shape (target: under 1,500 lines for the core)**

| Part | What it is |
|---|---|
| `senses` | one module, one state: life, light and time of day, my motion, the bar, enemies, ground near me; each with a confidence, each tested on a labelled set of real frames (my films and the player's) |
| `verbs` | about eight: walk (with jump-over), fight or pass, dig that way (smart cursor, held), light, go down an opening, retreat, use the bag, stand by safe. Each states its outcome and budget |
| `agent` | the single loop: runs one verb, the one hit reflex inside it, and stands by safe when a verb fails or the world surprises it |
| `ledger` | every verb call with meant, got, time, keys; hit rates and keys per outcome, compared with the player's log |
| brain (me) | picks the next goal from the milestone list with the full picture; reads the ledger after each run |
| replay | recorded live episodes (the two deaths tonight first) as regression tests |

**Build order, each step with a live gate by day in the test world**

| Step | Built | Gate before the next step |
|---|---|---|
| 1 | `senses` with a labelled frame set | life within 5 points on 100 real frames, day and night; enemies seen or "unknown", never "none" when one is there |
| 2 | `ledger` and the walk verb | 200 tiles each way, 5 of 5, at the player's key rate or below |
| 3 | fight or pass | a slime killed in 10 s losing under 15 life, 9 of 10; a zombie jumped past, 9 of 10 |
| 4 | light, dig that way | a dark place lit at the first try 9 of 10; a 10-tile tunnel with one held dig |
| 5 | go down an opening, retreat, stand by | into a cave and out alive, 5 of 5 |
| 6 | the brain picks goals from the player's milestones | one live hour by day with a stated purpose, no death |
| 7 | night | only after step 6 |

**What I am not sure of.** Reading enemies from pixels in the dark may stay unreliable; then the answer is light and distance,
not a cleverer reader. Hand-written verbs may not be enough for bosses; the player's film is there to learn from when that comes.
Steps 1-5 are several days of work, most of it live by day; I will not hide that behind practice numbers again.
