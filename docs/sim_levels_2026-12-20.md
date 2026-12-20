# Simulation by level (20 Dec 2026, evening)

The player, closing today's play: "the biggest progress from design perspective is addressing problem at appropriate complexity
levels ... you should work on your simulations now".

## Why the first simulation failed
`terraria/core/sim.py` (20 Dec afternoon) started at the top: whole night runs against a swarm. Its starting conditions were unknown
(I had no enemy reading, so where the enemies stood was guessed), it compared whole-run outcomes, and it was off by 22x on a held-out
run. A wrong level, not a wrong idea: the levels below it had never been checked against play.

## The ladder
One world, one rule: the REAL loop and units (`loop.py`, `holds.py`) run unchanged on a stand-in body; no pictures (readers are
tested apart, on stored pictures). A level may be used for a question only after ITS OWN gap test passes on runs it was not tuned
on, and only after the level below it has passed.

| Level | What it holds | Calibrated from | Question it may answer | Pass mark (held-out) |
|---|---|---|---|---|
| L0 body alone | walk, start-up, jump, fall, steps, one-tile ledges, fall damage | my `go` runs (events + key logs), films | will this walk arrive, how long, will a drop hurt | time within 25 %, outcome right 8 of 10 |
| L1 tools on land | smart cursor rules (one column, reach, a tree blocks, my width), dig time, `dig`/`descend`/`tunnel` | today's live digs with their pictures | will this dig sink me, how long | outcome right 8 of 10, depth within 1 tile |
| L2 one enemy | slime hop, zombie walk, contact, knockback, my sword's reach and damage, guard standing and moving | hit sheets, films 27-45, guard runs with the enemy's start read off the frozen picture | fight or run past one enemy: life and seconds | observed hits inside the simulated 10-90 % band 8 of 10, band at most 3 hits wide |
| L3 several, night | spawn rate, mixed enemies | the night runs (claude_14-23) | orders against a swarm | as L2, on whole runs |
| L4 my choices | legs, goals, when to stop and look | whole sessions | which plan costs less | not planned yet |

Everything measured carries its n. Every run of mine has one row in a run table (start conditions, commands, outcome, hits, seconds);
tuning rows and held-out rows are fixed by time before any tuning (tune: before 20:20; held-out: after), never moved.

## What I want from it first
1. L0/L1: the player's way down a shaft (stand on the edge, one tile wide, always on a safe tile) against my drop.
2. L2: by day among slimes, "stand and fight" against "run past with a jump": life and seconds per 100 tiles.
Neither is asked until its level has passed.
