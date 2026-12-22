# Rehearsal of the old quiz tasks, 22 Dec 2026 (evening)

Opus 5.5, for the 30 minutes of live testing and the 30-minute practical quiz tonight.
A simulation cannot test seeing. It can show where my plans contradict my own system, and it gives bugs by seed.
Every number below comes from a run I made today. Nothing was sent to the game.

## How it was run

- The plans are in `terraria/core/plans/quiz_T*.json`. Each has the goal (what, why, limit, measure, predict), the sheet, and the task lines.
- `rehearse.py plan` runs a fixed list of steps with no look between them. A task needs a look between steps (lit floor, a crystal, water).
  So I drove `rehearse.step` (the same engine `plan` uses) with a small pilot that reads only the look, as I would live:
  `terraria/core/rehearse_pilot.py PLAN SEEDS STARTS OUT`.
  Its rules between steps: a miss gets `found why=<the last outcome>` first; a by-look checkpoint gets `goal judge on`; then the first
  `cycle` line whose condition holds. The plan files are pilot plans: `rehearse.py plan` cannot run them (no `steps` key).
  The pilot is `terraria/core/rehearse_pilot.py`.
- Think time 35 s a step (rehearse's measured number). Goal set: 60 s. A judge: 15 s.
- Surprises per seed (lakes 4-60 wide, pits, walls, slime fields) come from the pilot's own seeded draw; the same seed gives the same world for every way.
- One change to `rehearse.py` (allowed: a missing piece of the simulated world): `RehearseWorld.text_events()` and `NUMBERS["gel_per_kill"]`.
  Before it, a slime kill gave no pickup, so `count.Gel` never moved. Now each slime kill gives one pickup event of 1-2 Gel (a GUESS from memory of the wiki, not read today).
- The game runs only during steps. In a 10-minute task the game moved 56-65 s (median, T2). A "dusk start" (4 game minutes to dusk) therefore never reaches night in 10 minutes. T4 and T5 set night at a fixed game second instead.

## 1. Per task: best plan against the alternatives

### T1 "find a cave, find a heart" (60 min; gen world; seeds 0-9, day and dusk = 20 runs each)

| Way | Cave reached | Median clock to cave | Heart seen | Heart used | Deaths |
|---|---|---|---|---|---|
| `quiz_T1_surface` (walk to natural openings, go down, explore) | **20/20** | 5:07 | 2 | 0 | 8 (7 in one run) |
| `quiz_T1_digdown` (dig down where I stand) | 6/20 | 4:54 | 2 | **2** | 1 |

- Neither way reaches the measure. The surface way finds caves; the dig way found the hearts only because seed 4 has one right under spawn.
- After the cave, both ways spend the hour turning at stops (explore east, west, descend 8). The explore loop covers little new cave per minute.

### T2 "a desert or a living tree in 10 minutes" (surface; the biome stands at +300 east; seeds 0-19)

| Way | Reached +300 | Median clock when reached | Deaths |
|---|---|---|---|
| `quiz_T2_golit` (go by the lit floor, at most 45; at an edge, explore) | 8/20 | 7:33 | 0 |
| `quiz_T2_explore` (explore 60 every step) | 7/20 | 6:08 | 1 |
| **`quiz_T2_obstacles`** (golit + a line per stop: wall -> tunnel 4, water -> go on with `dark=`, pit -> leap) | **11/20** | 8:29 | 0 |

- The other 9 runs end at a lake. No task line crosses a surface lake (below, fault 2 and 5).
- Day and dusk starts gave the same results (night never came in 10 minutes).

### T3 "kill exactly 20 slimes in 10 minutes" (surface, a field of 30 slimes at +40 to +320, a GUESS; seeds 0-19, seed 17 crashed in my pilot)

| Way | Median kills | Best | Exactly 20 | Runs with a death |
|---|---|---|---|---|
| `quiz_T3_wait` (guard at spawn, wait 30 s) | 1 | 3 | 0/19 | 0 |
| `quiz_T3_walk` (walk to them under guard; stop: `count.Gel>=30` in the loop) | 11 | 19 | 0/19 | 12 |
| **`quiz_T3_walkpicks`** (same walk; stop: 20 pickup events, my stand-in for `count.kill`) | **12** | 18 | 0/19 | 12 |

- These runs used `"span": 420` for placing surprises (seed 17 crashed on it). The files now say 320, so a replay of T3 by seed gives a different world from the one in this table.
- Walking beats waiting by about 10 kills. No way reaches 20 in 10 minutes here. Deaths (Green Slime) send me back to spawn.
- `count.Gel` as a kill count: 631 Gel for 442 kills (1.43 a kill). The one run that reached 30 Gel had 19 kills, not 20.
  `measure=count.Gel>=30` ends the goal at 15-30 kills. Pickup events matched kills one for one in every run (they are what `count.kill` should count).
  To swap: `measure="count.kill>=20"` and `truth.stop_by` = the loop's own counter; nothing else in the plan changes.

### T4 dusk falls during a task (surface walk east; night 45 game s in, about minute 4-5; seeds 0-19)

| Way | Under cover (3+ tiles) when night came | Alive at the end | Tiles gained after night (median) | Total tiles (median) |
|---|---|---|---|---|
| `quiz_T4_digin_pilot` (dig in when the look says dusk under 75 s, then tunnel) | 20/20 | 20/20 | 0 | 10 |
| **`quiz_T4_digin_lit`** (same, but a torch first when blind underground) | **20/20** | **20/20** | **31** | 41 |
| `quiz_T4_digin_sheet` (sheet line `when night -> task descend 12`) | 2/20 | 17/20 | 0 | 139 |
| `quiz_T4_guardwalk` (stay on the surface with the guard) | 3/20 | 18/20 | 1 | 239 |

- Dig-in before dusk, light first, then tunnel on: safe and still moving. The guarded walk gains more ground, but only before night.
- Zombies killed: 31 in each surface way across 20 runs (none underground).

### T5 T2 then T3 on the way back, dusk at about minute 20 of 30 (`quiz_T5_combo`, seeds 0-19)

| Measure | Result |
|---|---|
| Reached +300 east | 0/20 |
| Kills reached 20 (all on the way out: the field lies on the route) | 13/20 |
| Exactly 20 | 8/20 (5 runs overshot to 21-25 inside one step; 7 under) |
| Runs with a death | 17/20 (20 by slimes, 3 drowned) |

- The slime field on the way out stops the T2 leg: fights and deaths, back to spawn. The plan reached T3's count before T2's place.
- Counting between steps overshoots: kills come inside a step. An exact count needs the stop inside the loop (a `count.kill` until).

## 2. Self-consistency faults, ranked by simulated minutes lost

Minutes = think + game time of every step that gave no progress, summed over the runs named. "Replay" uses the pilot (`rehearse_pilot.py`), from `terraria/core`.

| # | Fault (first reason) | Minutes lost | Seed to replay | Kind |
|---|---|---|---|---|
| 1 | **Blind underground at night: every tunnel refused** "needs a look: night: sight needs blind told false" | 89 in 20 T4 runs; 30 in T5 | `pilot.py plans/quiz_T4_digin_pilot.json 0-0 day OUT` | Mistake of my plan: "light first" (memory: light-is-a-need, live-test-discipline). `quiz_T4_digin_lit` removes it (0 refusals). |
| 2 | **In water, no line of mine is allowed out.** explore: "in water ... explore not started"; `go way=back` NOT SENT by "walks past the light" (0 floor lit: water is not floor); `go ... swim=out` crashes | 48 in one T1 run; 32 in T5 (3 drownings) | `pilot.py plans/quiz_T1_surface.json 9-9 day OUT` (descend 8 into a pool, then 18 refusals) | Mistake: holds.py's own refusal text says "go way=<the bank> swim=out", and that line crashes (fault 3) |
| 3 | **`go ... swim=out` crashes the step**: `TypeError: Go.before() got an unexpected keyword argument 'swim'` (holds.py: `Go.want` takes `swim`, `Go.before` does not) | ends the run | `rehearse.py new 0 --world surface --goal 'what=x why=y limit=600 measure="by look: x" predict="at=3m:0,6m:1"'` then `rehearse.py step "go way=east tiles=5 swim=out" --first runs/flight_first.jsonl` | Mistake (code). Not changed: holds.py is not mine. Live it may crash live.py the same way (not checked) |
| 4 | **NO END EVENT**: the step's budget (25-30 s) is shorter than go's own after a hit (each hit adds 0.6 + 15 s stand) | 64 in T5; 21 in T3 walk | `pilot.py plans/quiz_T5_combo.json 0-0 day OUT` | Mistake of my plan (go's FIGHT is documented in holds.py) |
| 5 | **explore says "done" at +0 tiles** ("water ahead at 1", "a wall above my jump at 1") and the same call repeats with no lock | about 3-5 min in each of 12 golit and 13 explore T2 runs | `pilot.py plans/quiz_T2_golit.json 0-0 day OUT` | Mistake: memory "check when no outcome" (no gain is no outcome); the "missed before" lock never fires on "done" |
| 6 | **By-look checkpoints**: the 30 % and 60 % checkpoints fall due while I think, the next step is NOT SENT ("goal asks a look"), then a judge | 1.4-1.7 per 10-minute task; 0.8 per hour task | any by-look plan, e.g. `pilot.py plans/quiz_T2_golit.json 0-0 day OUT` | Mistake already named in docs/flight_2026-12-22.md ("a judge given after the checkpoint time but before the next key call did not count") |
| 7 | **Slime fights kill me on the walk**: guard while walking, 12 hits median, 12 of 19 T3 runs die | 11 in T3 walk (respawn and walk back not counted) | `pilot.py plans/quiz_T3_walk.json 1-1 day OUT` | Missing knowledge: the simulator's slime damage and hits per kill are placeholders (foes.py) |
| 8 | **Dig-in at the night event is too late**: "a hit at N tiles down: let go" | 22 in 20 T4 sheet runs, 3 deaths | `pilot.py plans/quiz_T4_digin_sheet.json 0-0 day OUT` | Missing ability: no reading for "minutes to dusk" in the loop's grammar (only `night`), so a sheet cannot dig in before dusk. CLAUDE.md: dig-in "only works when finished BEFORE the first enemy arrives" |
| 9 | **Night respawn cycle**: dead at night, respawn at spawn on the surface, dead again | 7 deaths in 18 min (T1 dusk seed 2) | `pilot.py plans/quiz_T1_surface.json 2-2 dusk OUT` | Mistake: memory avoid-the-trap ("leave a bad respawn place at once") |
| 10 | **Hold "back" fails in water when I swim on purpose**: my `go dark=...` into a lake fires the sheet's `wet -> hold`; back cannot hold in water; frozen | 3-4 in T2 obstacles (seeds 9, 10, 13) | `pilot.py plans/quiz_T2_obstacles.json 13-13 day OUT` | Mistake of my plan: the sheet says "water is not ground" while the step says "swim". One of them must change (`goal sheet FILE` before the crossing) |
| 11 | **'pick' never came to hand (not seen lit)**: dig or tunnel in the dark | 6 in T4 sheet; 5 in T5 | `pilot.py plans/quiz_T4_digin_sheet.json 7-7 day OUT` | Same root as 1: the hand check reads a lit slot; no light, no tool |
| 12 | **Pace check freezes the loop** ("goal behind at 30 %"), then refuses until found | about 1.3 per T3 run | `pilot.py plans/quiz_T3_wait.json 0-0 day OUT` | Not a fault: the pace really was behind (0 of 9). It works as designed |
| 13 | **explore calls a pit a wall**: a 2-wide, 6-deep pit ended explore with "a wall above my jump at 3 tiles" | ends the T2 run (seed 10) | `pilot.py plans/quiz_T2_golit.json 10-10 day OUT` | Unclear. Same words as the unexplained live stop in docs/flight_2026-12-22.md |
| 14 | **A crystal aim mined a tile**: the first `use item=pick` at the look's crystal (dx, dy) broke a block; the second missed; the third took it | about 1.5 (T1 digdown seed 4 day) | `pilot.py plans/quiz_T1_digdown.json 4-4 day OUT` | Unclear: cause not established (the loop runs 2.4 s of game before the first task; I may have moved) |

Not faults of my system: the T1 dig plan reaching the world's floor (150 deep) is my pilot's rule; the T3 seed 17 and early T4 crashes were my pilot placing surprises outside the world.

## 3. What the simulator cannot say (the live 30 minutes must check these)

| Task | Not tested here | Live check |
|---|---|---|
| All | Seeing: the look is the world's truth on lit tiles. No misreads of sight.py, scene.py, the minimap or the breath meter | One look per obstacle kind, compared with the picture |
| All | Real timing: 35 s a step is a fixed number; the game's lag and tick times are not real | Time three steps with the clock |
| T1 | Where openings and crystals are; a crystal's look under water or in the dark | Is an explore stop at a real cave mouth named as a drop or a pit? |
| T2 | Biomes do not exist here (+300 stands in). Real lakes, trees, hills | Explore on open sand: does "a wall above my jump at 1" come again? (fault 13) |
| T3 | Slime numbers, their damage, hits per kill, Gel per kill, pickup range | One minute walking by day: slimes met, hits taken; does the pickup text give one event per kill? |
| T4 | Zombie spawn rate and reach; how long descend 12 takes on real ground | Dig in at dusk minus 75 s: seconds to 12 deep, and hits taken on the way |
| T5 | Everything above, chained; the game-to-wall time ratio (here about 1 game s per 3.3 wall s with fights) | Note the game clock at minutes 10 and 20 |

## 4. Sheet lines that mattered in more than one task (candidates for abilities)

| Line | Tasks | Why it should be an ability |
|---|---|---|
| `wet -> hold` (back to dry ground) | all | Holds fine on land; in water it fails and nothing else may act (faults 2, 3, 10). A water exit is a body skill, not a sheet line |
| `hit -> stance guard` | all | Fired in every run with enemies. It belongs inside go and explore |
| Dig in before dusk (descend 12) | T1, T4, T5 | Needs a "minutes to dusk" reading. As a sheet line on `night` it came too late (fault 8) |
| Underground and blind: torch first | T1, T4, T5 | Without it every tool is refused (faults 1, 11) |
| An answer for each explore stop (wall -> tunnel, pit -> leap or descend, water -> ?) | T1, T2, T5 | The same table in three plans. Water has no answer: no bridge, no platform task exists |
| A slime near: stand and guard 8 s | T3, T4, T5 | The guard already does it on a hit; standing for one seen ahead is the same skill |

Files: plans `terraria/core/plans/quiz_T1_surface.json`, `quiz_T1_digdown.json`, `quiz_T2_golit.json`, `quiz_T2_explore.json`,
`quiz_T2_obstacles.json`, `quiz_T3_wait.json`, `quiz_T3_walk.json`, `quiz_T3_walkpicks.json`, `quiz_T4_digin_pilot.json`,
`quiz_T4_digin_lit.json`, `quiz_T4_digin_sheet.json`, `quiz_T4_guardwalk.json`, `quiz_T5_combo.json`.
Rows per run: `out\*.jsonl`.
