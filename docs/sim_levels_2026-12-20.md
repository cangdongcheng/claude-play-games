# Levels: simulations below, scenarios and decisions above (20 Dec 2026, evening)

The player, closing today's play: "the biggest progress from design perspective is addressing problem at appropriate complexity
levels ... you should work on your simulations now". And: "we will need V&V for every level, for lower levels simulations i will
call them, higher levels will be scenarios and decision makings".

## Why the first simulation failed
`terraria/core/sim.py` (20 Dec afternoon) started at the top: whole night runs against a swarm. Its starting conditions were unknown
(I had no enemy reading, so where the enemies stood was guessed), it compared whole-run outcomes, and it was off by 22x on a held-out
run. A wrong level, not a wrong idea: the levels below it had never been checked against play.

## Two kinds of level
- **Simulations (L0-L2):** physics I can measure. The world is small enough that the starting conditions of a real run can be read
  off its picture and the same run repeated in the simulation. Validated by numbers against my own play.
- **Scenarios and decision making (L3-L4):** situations and choices. The starting conditions cannot be reproduced (a swarm, a whole
  evening), so a number-for-number gap test is the wrong tool (that is what failed). A scenario is a situation put to the mind; what
  is checked is the decision, against the player's decisions and against how such decisions turned out live.

## V&V for every level
Verification: is it built as specified (my own checks, offline). Validation: is it right for its use (only against play: mine, or
the player's). The two are reported apart, each level by itself, and a level is used for a question only after its own validation
passed and the level below it passed.

| Level | Kind | What it holds | Context of use (the question it may answer) | Verification | Validation and pass mark |
|---|---|---|---|---|---|
| L0 body alone | simulation | walk, start-up, jump, fall, steps, one-tile ledges, fall damage | will this walk arrive, how long, will a drop hurt | `world.py selftest`; the real loop and units run on it unchanged; tune rows replay | held-out live `go` runs: time within 25 %, outcome right 8 of 10 |
| L1 tools on land | simulation | smart cursor rules (one column, reach, a tree blocks, my width), dig time, `dig`/`descend`/`tunnel` | will this dig sink me, how long | self-test of each rule against the picture it came from | held-out live digs: outcome right 8 of 10, depth within 1 tile |
| L2 one enemy | simulation | slime hop, zombie walk, contact, knockback, my sword's reach and damage, guard standing and moving | fight or run past one enemy: life and seconds | each enemy number traced to its measurement (n, how); self-test of contact and reach | held-out live fights with the start read off the picture: observed hits inside the simulated 10-90 % band 8 of 10, band at most 3 hits wide |
| L3 scenarios | scenario | a situation with several things at once (swarm at night, a pit ahead at a run, low life far from cover), drawn from real moments | does my rule set choose well here | the scenario is a real moment (film + frame + keys), not invented; the mind's answer is produced by the same code that runs live | agreement with the player: their labels and their own plays of the same scenario (scenario page, label page); pass mark set per batch before it is shown |
| L4 decision making | decisions | goals, legs, when to stop and look, what is worth the time | which plan costs less; is the goal the right one | every decision logged with its purpose, measure and stop rule; the checklist ran | live outcome only: goal reached or not, time, deaths, against the measure stated before the run |

Rules that hold for every level:
- Everything measured carries its n. Unmeasured numbers are marked unchecked.
- Every run of mine has one row in a run table (start conditions, commands, outcome, hits, seconds). Tuning rows and held-out rows
  are fixed by time before any tuning (tune: before 20:20 on 20 Dec; held-out: after), never moved.
- A level that does not pass is not believed, and questions that need it wait or go to live play.
- A fault found above is first looked for below: a wrong decision in L4 may be a wrong number in L2.

## What I want from the simulations first
1. L0/L1: the player's way down a shaft (stand on the edge, one tile wide, always on a safe tile) against my drop.
2. L2: by day among slimes, "stand and fight" against "run past with a jump": life and seconds per 100 tiles.
Neither is asked until its level has passed.

## Coordination across levels (the player, 20 Dec: "what about those where we need multiple levels coordination? i dont know how we gonna evaluate that and how you will evaluate yourself")
Per-level V&V checks parts. Coordination faults live between parts: every part met its own prediction and the whole still missed.
Today's examples: the smart cursor check ran before the first light pulse (tunnel run 3); the guard held the hand the dig needed;
the tunnel finished and nobody held the body for 10 s (3 hits); I launched a leg into a slime my own picture showed.

Three measures, all taken from logs I already write (events, tick trace, film), none needing my opinion:
1. **The residual.** For every run with a stated measure: did the whole meet it, and did every unit meet its own prediction.
   "All units met theirs, the whole missed" = a coordination fault, owned by whoever composed the units (a level above them, or me).
   Counted per run; its share of all misses is the number to watch.
2. **Handoff measures.** Seconds with no task and no stance between two tasks; channel conflicts (a unit refused a channel another
   held); age of the picture I acted on; orders given against what the last picture showed.
3. **Integration runs.** Short composed tasks with one end measure that no single level can meet alone (e.g. "from the surface by
   day to 10 tiles underground, lit, no hit"). Each simulation level may only be composed into one after it passed alone; the
   composed run is validated live like any other, and its misses go through the residual.

## How I evaluate myself, and where I cannot
- What I can judge alone: anything with a recorded number and a prediction stated before the run (purpose, measure, pass mark, stop
  rule). The score is the prediction hit rate per level: how often what I said would happen did. I only compare; I do not grade.
- Attribution is by rule (the lowest unit whose own prediction failed; if none, the residual), not by how the run felt.
- What I cannot judge alone: whether the goal was the right one, and anything that rests on my reading of a picture: the eye that
  played is the eye that reviews (today: an open shaft read as roofed, a ledge as a secret, a torch as the floor). There the judge
  is outside me: the player's labels, their own play of the same scenario, or a second reading by an agent that has not seen mine.
- Not built yet: the residual counter, the handoff measures, the integration runs.
