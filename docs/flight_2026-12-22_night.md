# Second flight, 22 Dec, night: 30 minutes in Journey before the practical quiz

Written mid-afternoon, before the session. The player: "tonight you will have 30 min for calibration or journey mode for testing and a
30 min practical quiz, about a combination of the old tasks." Starts when the player says.

## Purpose

Everything built since the noon flight is checked offline or rehearsed only. This session asks the game the questions only it can
answer, in the order of what the quiz is most likely to need. It is validation of a few things, not a tour of everything.

Start state (left at 12:18): Journey world "The Region of Birthdays", Claude 5, parked on the west shore of the desert lake about 215
tiles east of spawn; noon, god mode on, spawn rate x1, bag closed.

## Before the game is touched

1. The whole plan below goes through `rehearse.py plan` and comes back with no refusal and no idle stretch. Anything it shows is
   settled before the session, not during it.
2. Every command is in a file, one line each, with the outcome I expect beside it.
3. Recorder on (`claude_66`), the game's timer on, `powers.py state` read.
4. No process of mine or of an agent is running (the noon flight was slowed by a stray one).

## The experiments

Changed after the rehearsal of the old tasks (`docs/rehearsal_2026-12-22.md`) and the patrol test: the ask with a sword in hand is
out (a blind patrol named 2 creatures in 10; the ask stays off tonight), dusk is in (a 30-minute quiz crosses dusk or dawn; digging
in before dusk was 20 of 20 in rehearsal, after nightfall 2 of 20).

| # | Min | Question | How | Measure and pass mark | If it does not pass |
|---|---|---|---|---|---|
| 1 | 7 | Does a walk end dry at a lake, and is there a way out of water? | Three walks east into the lake from 10, 20 and 30 tiles back, sheet: when wet, hold; hold=back. Then one start standing in the shallows: `go way=west swim=out`. | 3 of 3 end on dry ground and none says "done"; never more than 2 s in water (film). The wet start ends on the bank. | Read the first trace row with wet=True against the film: sense or wiring. No fourth walk. |
| 2 | 4 | Does the holding state hold in the game? | Walk west 100 tiles with the same sheet and an "until" that has no line, set to turn true at 4 s. | Back at a marked safe place inside its budget, outcome checked, the game not paused. Walk ticks: 95th percentile under 0.2 s. | Note where it stopped and why; pause is the fallback. |
| 3 | 8 | Can I kill exactly 5, and what does a slime fight cost? | Spawn x10 by day, guard stance, the kill counter and the pickup reader running; run until the counter's HIGH bound reaches 4 (stopping on the low bound can overshoot), then one at a time with a look, and the Gel in the bag as the hard check: slime kills lie between half the Gel gained and all of it. | Exactly 5 by the film. The counter's low..high bound contains the film's count at every kill. Hits taken per kill and seconds per kill, from the film (rehearsal had me die among slimes in 12 of 19 walks: a guess to be replaced by this number). | The film gives the per-kill misses: that is the data the counter needs. |
| 4 | 6 | How long does digging in take, and does the sun clock read the sky? | `powers.py time dawn`, `noon`, `dusk`: one picture each for the sun clock (three known times). Then by day on flat ground: descend 12 and a roof, timed from the first key to "under 3 tiles of cover". | Sun clock within 45 s at the three set times. Dig-in time measured twice; the sheet's dusk line gets that time plus a third as its lead. | No sun clock: dusk time read by eye at the first look of the quiz and written into the goal as a clock checkpoint. |
| 5 | 2 | Does the game name a creature standing in the dark? | It is night after experiment 4: spawn x10, one row sweep beyond my light. | An answer either way, from 20 stops or more. | None needed: it is knowledge. |
| 6 | 2 | Put back | Noon, god on, spawn x1, bag closed, parked. `powers.py` does it and reads it back. | State read by tool and by eye. | By hand with `menu_click.py`, as at noon. |

No minute is unassigned: an experiment that runs over its minutes is cut, not extended, and the next one starts on time. If the
session starts late or short, the order of dropping is 5, then 2.

Not tested tonight, and why: crossing a lake (no bridge task exists; in the quiz a lake means the other direction, or the bank);
finding a heart inside a cave (rehearsal: 0 of 20 by the explore loop; in the quiz that part is flown by my own looks).

## Rehearsed (18:54 to 18:57, `rehearse.py plan plans/flight_2026-12-22_night.json`, exit 0 on the third run)

The simulator found two contradictions between my plan and my own system before the game was touched:

1. **Every walk into the lake was refused** by "walks past the light": the picture shows where the lit floor ends, so a 30-tile walk
   toward water 11 tiles off is not sent. My plan, not the system: each lake walk now carries the logged reason
   `dark="test of the wet stop: god mode on, the lake itself is the target"`, and the 100-tile walk of experiment 2 is cut to the lit 50.
2. **After a walk that ended in water, the way out was refused** by "missed before". Two parts. The system: while a reading says I am
   in water, the way out now passes that lock (leaving water is not a second try at what missed; `travel_test.py` A2b). My plan: in
   the rehearsed case I stood only ankle deep, so the cause was owed: the step is now `found why="..."` and then the way out.

With these the three lake walks end "done back: at the safe mark, dry" in the simulator, and the start from the water ends on the
bank. Not rehearsable: the `until` of experiment 2 (the plan runner does not simulate it; `sheet_test.py` covers it on stand-ins),
and everything about seeing.

The lines of experiments 1 and 2 are the `tasks` of that plan file, in order. The sheet for the session: `wet -> hold`,
`hit -> stance guard item=sword side=auto`, hold `back`, safe `start`. For experiment 3 one line is added:
`count.kill_slime_high>=4 -> call` (in the quiz: the target minus 3).

## Stop rules

The clock, the player, or a reading I cannot explain twice in a row (then park and look once). Not: a failed experiment. God mode
stays on for the whole session; a death here would be a fault of the tools, and would be logged.

## What each result changes for the quiz

- Experiment 1 passes: I walk by sheet in the quiz. Fails: every walk is checked by a look before water, as at noon, and I say so.
- Experiment 2 passes: the unforeseen goes to the holding state. Fails: pause, as before.
- Experiment 3 passes: an exact count runs on the counter with looks only near the target. Fails: Gel as a lower bound and a look per kill from the half-way point.
- Experiment 3's cost per kill decides whether I walk through slimes or round them on the way to somewhere else.
- Experiment 4 gives the lead time for "dig in before dusk". With the sun clock it is a sheet line; without, a clock checkpoint from my first look.
- The sheet relies on "when hit"; "when enemy" is not used tonight.

## After

Hit sheet first if I was hit. Film to mp4. Results into this file as a table, verification and validation apart. No push without
the player's word.

## Results (flown 19:12:20 to 19:36:34, 24:14 of 30:00; film `claude_66`, 590 MB; god mode on throughout, no death, no hit)

Everything here is validation in the Journey world (difficulty at half, time frozen). Truth for the kill counts is still on the film.

| # | Question | What the game said | Mark |
|---|---|---|---|
| 1 | Walk ends dry at a lake | The walk ended at once, dry, when it saw water 12 tiles ahead: it did not move at all, said "no outcome", and locked `go` until a cause was given. The wet gate was reached only by pushing myself in with a plain key hold. | dry: pass (1 walk); 12 tiles short and a lock: not what a travel task wants |
| 1 | The wet reading in real water | wet read true on 3 of 3 starts in the lake, false on every dry look; depth called "head" while the breath meter said not under | pass; depth label wrong |
| 1 | The way out of water | `go way=west tiles=6 swim=out`: out in 2.8 s (7.5 tiles) and in 3.2 s (10.1 tiles, from 5 tiles in) | pass, 2 of 2 |
| 1 | Holding state from a start in water | FAILED: the sheet's `safe=start` marked the wet starting place as safe, "back" had nowhere to go, froze after 4 s. A second try was confounded by my own key hold. | fail (mistake: a wet place is never a safe mark) |
| 2 | Holding state from dry ground | an `until` with no line turned true at 4.1 s: back at a body-made safe mark in 2 s, dry, standing, inside its budget, game not paused | pass |
| 2 | (found on the way) | `step.py` waited the full 25 s after the hold had replaced the walk: 21 s idle | mistake |
| 3 | Exactly 5 | Not reached. In the first loop the counter called me at "up to 4 slime kills" after 2 bars gone and one Gel line of 2 (true kills by the picture: 1 or 2). In the next loop the upper bound jumped from 4 to 7 on one unsure kill. Standing guard at spawn with slimes all round: 0 kills in 100 s. In the pit among them: 3 kill episodes in 75 s. | fail: upper bound loose within a loop and wrong across loops; waiting does not kill |
| 4 | Sun clock | noon read as 449.3 s to dusk (truth 450) at 1920 wide; at the set dawn and dusk it gave no reading (sun or moon at the edge) and kept the carried time; time is frozen here, so carrying could not be tested | noon pass; edges no reading |
| 4 | Dig-in time | in dirt: 12.1 tiles in 15.5 s; torch 2.5 s; two roof blocks 7.2 + 5.2 s; about 60 s of wall clock in three steps. In sand: 3.9 tiles in 40 s and out of time. (Corrected after the film: the reading was right. I stood 4 down with one foot on a ledge beside the hole my pick had dug 16 deep; I fell into it 25 s later. My first note here, "the sides fell in, the reading was wrong", came from the later picture and was my mistake.) | dirt: measured once; sand: the dig and my body disagreed and nothing acted |
| 4 | Out of the shaft | a stair up needed 5 calls, each ending "no outcome (blocked)", about 95 s, and ended under a tree's lip: not fully out. In the sand shaft the stair would not start (the view read my shaft wall as a drop). Save, exit and rejoin: 86 s, at spawn. | stair: fail as a single call; rejoin: works |
| 5 | Names in the dark | 306 pointer stops at night, 89 with a name line, every named creature plainly visible: the surface at night is not dark enough to answer | not answered |
| 6 | Put back | spawn x1, god mode read ON, noon, bag closed, parked | pass |

First live use, worked: `powers.py spawn|time|god`, the menu path out of and into the world, `sunclock` in the loop, `kills` in the loop, the sheet lines `wet`, `count.X>=N -> call`, `until` -> hold.

### What this changes for the quiz

- **Water:** a walk that sees water stops at once and needs a cause before the next walk. At a lake I give the cause and take the other direction. If I am ever in water: `go way=<bank> swim=out`.
- **The unforeseen:** the holding state is used (it held from dry ground). Before the quiz: a wet start is not a safe mark.
- **Exact count:** not on the counter's upper bound. Gel in the bag bounds the kills (half of it to all of it); I walk to the slimes, and from half-way to the target I look after each fight. The counter runs as a second witness only.
- **Dusk:** dig in on dirt, never sand, never under a tree; the lead is 90 s (60 s measured plus a third). The sun clock gives it when it has seen the sun; otherwise my first look does.
- **After a dig-in:** leaving by stair costs about 2 minutes and may end under a tree; leaving by save and exit costs 1.5 minutes and lands at spawn.

State left: The Region of Birthdays, Claude 5 at the foot of my stair beside the shaft about 20 tiles west of spawn, noon (frozen), god mode ON, spawn x1, difficulty as found, parked.

## Upgrades made from these results (22 Dec, 19:40 to 21:00; simulator and film only, none flown)

| Finding | Kind | What changed | Checked by |
|---|---|---|---|
| A walk stopped dead at water seen ahead and locked `go` | missing ability | one rule for every obstacle seen ahead (water, drop, wall): walk to 8 tiles short of it, stop standing, name it and how far short; a tile or more gained is done, no lock | travel_test E1-E4; held-out lake cases unchanged (11 of 11 found) |
| `step.py` idled 21 s after a hold replaced its task | mistake | the step ends when its task ended, was replaced (it follows the replacement) or the loop froze, and says which | travel_test F, a replay of the 19:19:49 events: ends at +4.1 s |
| Preflight predicted from a picture older than my last move | missing knowledge | after a logged input that moves me, wet / light / lit floor are unknown and the cure (a look) is named; a warning, not a refusal | travel_test G; 0 of tonight's 71 steps affected. A bare key hold by menu_click leaves no log line: still unseen |
| The stair out needed 5 calls, each "blocked" | mistake | the tunnel has its own legs (no walker stops); a dig that changes nothing for 5 s turns its aim; "OUT" only on open ground after a rise | shaft_test: 12-deep shaft, 8 calls and 35 s before, 1 call and 31 s after; with trunks on the lip 1 call, 37.5 s |
| My own shaft wall read as a drop | mistake | no pit where the lit cells look solid; a remembered drop stops a walk, not a dig | shaft_test on the 19:25:18 picture; held-out films: 4 of 4 and 12 of 13 changed readings right (1 real drop lost); day score unchanged |
| Dig with one foot on a ledge: the hole deepened, I did not sink | missing ability | after 3 s of changes below without sinking, a short step to one side, then the other; the outcome says so | shaft_test (stand-in): out of time before, done in 11 s after |
| Every step marked its own start "safe" without a look (28 marks, some in water or in a shaft) and forgot the body's safe marks of the step before | mistake | the start is marked once per run; the run's safe marks are kept with its sheet and carried to the next loop; a place my readings call water is never a safe mark; 18 wrong places withdrawn from the Journey world's memory | sheet_test S8, travel_test A3b |
| The exact count | missing ability, one level down | kills on film labelled: 9, all mine (the guard "0" was 1). Live, the text reader caught the drop lines of 2 of 9; bars were placed 7-8 tiles from my sword. New reading `count.kill_best`; rule from the labelled stops: stop at best >= N-3, then look after each kill. The senses themselves: in work | kills_test: held 6/8, 8/8, 7/9, 0 false (unchanged); tonight's film (tuning) 5/5, 5/5, 6/9, 0 |
| Which blocks fall | new knowledge | `terraria/knowledge/falling_blocks.json` (wiki: Sand and its variants, Silt, Slush). No reader yet: nothing on film to score one | - |

Rehearsal of the obstacle plan (`quiz_T2_obstacles`, 20 seeds): reached 11 of 20 before and after, no deaths; held-out seeds once, 10 of 20. No run crossed its lake: the plan has no bridge.

### Rehearsal on the upgraded system (simulator, tuning seeds 0-19, pilot plans as this afternoon)

| Plan | This afternoon | After the upgrades |
|---|---|---|
| `quiz_T1_surface` (cave from the surface, then a heart) | cave 20/20, heart seen 2, used 0, 8 deaths | cave 20/20, heart seen 3, used 1, 4 deaths |
| `quiz_T5_combo` (far place, then exactly 20 slimes) | far place 0/20, exact 8, deaths in 17 runs | far place 15/20, exact 4, overshot 11, deaths in 16 runs |
| `quiz_T3_walk` (exactly 20 by walking to them) | median 11 kills, deaths in 12 runs | median 10.5 kills, deaths in 12 runs |
| `quiz_T4_digin_lit` (dig in before dusk, torch, tunnel) | 20/20 alive | 20/20 alive |
| `quiz_T2_obstacles` (far place past lake, pit, wall) | 11/20, no deaths | 11/20, no deaths |

The combined plan counts between steps, so kills inside a step overshoot; it does not yet use the stop in the loop. The simulator's slime field is a guess (this morning, live: 5 kills in 10 minutes, no death). No run crosses its lake.

Later the same evening: a sheet's `call` line fires once per rise across the loops of a run (the 19:19 loop froze at once on a count already reached); the kill counter's crops are kept in a ring for replay; the two senses under the counter (text lines, health bars) were found to be where the kills were missed.

## The ocean quiz, 21:23-21:41, and the night's upgrades after it

Quiz: "find the ocean in 20 min". **Failed.** Claude 4 in Claude Test 1, entered at dusk. Best 360 tiles east of about 2,800; deaths 87 (zombie, at a living tree) and 88 (demon eye); left by save and exit at 17.6 min with 11 life. Film `claude_67`; hit sheets, timeline and speed study in `terraria/core/runs/ocean/`.

Whose problem: mine, by level.

| level | what the evidence shows | kind |
|---|---|---|
| mind | the sum was never done (2,800 tiles at my whole rate of 2.5 tiles/s = 19 of 20 min); a surface task started at dusk with no line for night | mistake |
| mind | 11-18 of 20 rehearsed minutes went to my own rounds between steps, answering named stops the same way each time | upgrade |
| senses | the sun clock read nothing at dusk; the attacker's side was read right in 3 of 19 hits (visible by eye in 14); no light: 10-40x darker on the enemy's side than the player's night fights | upgrade |
| body | 14 of 19 hits while standing, swing facing the attacker in 5; no way past a trunk or a pond; a stall to 0 against a rise before each jump | upgrade |
| interlocks | heal refused in the dark; a whole step refused when its first task was the cure; the holding state walked into the harm; dead, no loop could start | mistake |
| conduct | a guessed pickaxe slot; un-parked at life 13 with a zombie on me; a heavy agent left running during live play (the game ran at about 51 updates a second) | mistake |

Upgrades (all on stand-ins, films and the simulator; **none validated live**):

| upgrade | where | checked by |
|---|---|---|
| goal intake: the sum against my measured rates; night inside the limit needs a sheet line | `goalrec.py`, `knowledge/rates.json` | goalrec selftest |
| interlocks follow their reasons (actions declare if they need sight); steps sent in part; hold asks where the harm is; respawn wait; names from the screen | `gamepad.py`, `knowledge/actions.json`, `preflight.py`, `step.py`, `holds.py`, `loop.py`, `live.py` | quiz_ocean_test, dark_guard_test |
| sheet lines that answer a task's named ending: one loop runs a journey | `goalrec.py`, `loop.py`, `step.py` | chain_test |
| walk: runs on when the harm is not ahead; walks a shallow drop; crosses a pond when chosen; jumps before a rise | `holds.py` Go, `knowledge/travel.json` | travel_test |
| guard: melee at the weapon's reach, light first, yields to a task | `holds.py` Guard, `knowledge/weapons.json` | melee_test (12 of 12; the old guard failed 5) |
| sky as a clock at dusk, night, dawn | `sunclock.py` | sunclock_test; quiz film: "night within 2 min" 58 s before dusk |
| text reader | `gametext.py` | held-out 39 -> 46 of 69 lines, false 3 -> 2 |
| nearest harm reader | `harm.py` | **does not hold**: held-out false alarms 16 of 23; bar cue only, not wired in |

Rehearsal of the ocean task, simulator, seeds no agent used (300-309), `plans/quiz_ocean_sheet.json`: by day reached 7 of 10 in 5.6-12.3 min, no deaths; by night 1 of 10, 54 deaths. Night is not solved.

Corrections of my own statements: I was not killed in the bag (life reached 0 before the bag key); film distances made with 14.07 px a tile read 1.32x too low (the game draws 16 px tiles at 1920, filmed at 1280: 10.67 px).

The next live session must check, in the Journey world first: the guard drill (does the swing turn without a release with the Wooden Sword; taps under 0.15 s; torch first at night; yields and retakes); heal in the dark; a loop started while dead; names read from the screen; a pond crossing and the way out; jump-before / blocked counts on a walk; a flat 5 s run three ways (nothing else running, recorder on, full loop with the swing held) with the update counter on screen.

## Retro check, 23 Dec 01:15-01:24 (Claude 5, Journey world, god mode on; films claude_69 to claude_77)

The player set Lighting to Retro for speed and asked for a quick 10-minute test. Plan `terraria/core/plans/check_2026-12-23_retro.json`. Two of five experiments ran.

| what | prediction | seen | |
|---|---|---|---|
| game speed, standing, recorder on | 58+ ups | 61 | holds |
| game speed, 5 s run, recorder only | 58+ ups | median 60, lowest 52 (13 readings) | holds |
| game speed under my loop | 58+ ups | 58-61 ups in every loop trace of the later window (I had read the trace at the wrong level) | holds |
| walk 50 east under the loop | arrives | 50.4 tiles in 13.7 s, 5 jumps: 4 before the rise, 1 after being blocked (first live use) | rough ground, not a flat speed |
| walk west with the guard up | runs | refused: "0 of floor lit" | the picture was of a minimised window |
| night read | night | night: known true; a torch took the dark share from 100 % to 62 % | holds |
| creatures, guard drill, sky clock | - | not run | time |

Findings that were not in the plan:
- **The game window now minimises when another window is in front** (my park). Three things break on it: the recorder ends at every park (eight short films), the look taken after a step's freeze is a picture of a 199 x 34 window (sight 0, "0 of floor lit"), and a click sent before the window is restored goes nowhere. `windows.bring_to_front` now restores first. Whether a setting changed with the lighting (fullscreen) is not known: I did not read the settings.
- `live.py names` read 0 of 10 slot names; the told names of 22 Dec were used.
- At midnight the dark guard refused the powers menu click after the menu key had gone out: the bag stayed open, and the next step failed with "no slot lit". A menu sequence refused half-way must close what it opened.
- An old 'place missed' lock from another world, a stale-names lock and the goal's checkpoint each cost a call: about 2 of the 10 minutes went to my own interlocks.
- Night in Retro: the surface is nearly black beyond the torch and the sunflowers.

State left, 01:24: game open in this world, parked (minimised). Noon, god mode ON (set and read 01:20), spawn x1 (never changed), bag closed, torch in hand, the fps counter ON (F10, `menu_click.py fixed:ToggleFPS`). Claude 5 stands on the surface about 50 tiles east of where it entered, a torch placed beside it.


## Journey window, 23 Dec 01:30-02:50 (the player: "free to do whatever you want to test and fix in journey mode", 2 hours)

Films: claude_78 (to 02:48). World: The Region of Birthdays, Claude 5, Retro lighting. No death. Commit b20c7ae.
Labels: M = my mistake, U = upgrade, K = new knowledge. "Live" = seen working in the game once; nothing here is seen twice.

| what | label | result |
|---|---|---|
| game speed | K | 58-61 ups under my loop in every trace, with the recorder on. Twice the loop froze itself on "tick too slow" (0.31-0.46 s): both times an agent was working beside the game |
| walk speed | K | 327 tiles west in 37 s; 392 east in 52 s at dawn; 800 east in 81 s by day without a stop (9.9 tiles a second, 80 jumps before the rise) |
| false "under water" | M | the breath meter read 1 bubble on the forest backdrop while I jumped and ended 9 walks; the meter must now show its own colours |
| walk west | M | fell 31 tiles into a Corruption chasm that was in view 25 tiles ahead: the walk read 9 columns ahead at 9 tiles a second |
| far ground line (groundline.py) | U | reads the ground's height to the screen's edge from the minimap; 87 % of columns within 1 tile on held-out looks; a hole it names is a cue to slow to a crawl, the near view decides. Its speed rule is off (it made an easy simulated route take 24 stops). Live: slowed before holes on every patrol leg, no false stop in 800 tiles |
| unit mistake in that rule | M | the agent divided the view's place by 16, the body uses 12.13 points a tile: found by rehearsal before the live run, not by its own test |
| night guard drill | K | 114 s at midnight: 4 hits, 4 kills. At ten times the spawn rate: 3 hits in 3 s, frozen at life 54, left by the menu (no death). The guard does not hold a swarm |
| item names by day | M | the name line was not read on a bright sky (0 of 10), so every told name was refused and the guard never swung on the first patrol. The backdrop is now taken out of the line: 26 of 32 day looks read that were not, none lost; "Wood" no longer wins over "Wooden Sword" |
| slime patrol | K | walking 100-tile legs with the guard up: 5 counted kills in 3 minutes, no hit (standing and waiting gave 5 in 10). 20 would need about 12 minutes |
| exact count | open | the loop stopped itself at count 4, but the counter is unsure: 5 more kills were "far from my swing" and not counted, and 5 Gel came in. Exactly-N is not validated |
| bridge (holds.Bridge) | U | first live use: 48 Dirt Blocks over a 42-tile lake in 43 s, far bank reached, 1 miss, reach 18.5 tiles |
| sheet endings | M | "ended go: in water" answered a walk stopped before a hole ("in" inside "ending", "water" in the remembered notes): whole words in the ending's own statement now |
| holes at night | M | at dawn the far line called a plain slope "a hole 6 wide": no hole is claimed without daylight now |
| hillside east (+850) | K | a jungle hill whose foot is a wall 6-11 tiles high over a cave mouth. The walk followed the mouth into the hill and was blocked in the dark |
| open sky (opensky.py) | U | says open sky / under a roof / unknown from the minimap; 23 of 23 and 14 of 15 by eye. Live: the walk ended "LEFT THE SURFACE ... open sky 24 tiles back" at that hill: named, but 24 tiles in |
| stair-up tunnel | open | `tunnel aim=up_east` changed nothing in 24 s (smart cursor box not confirmed) |
| powers menu | M | "dawn" is 4:30 and still night; my first ocean run started in the dark with a by-day reason |

Open for a whole task: a way over a lip higher than my jump and over a chasm (the bridge agent is on both); night travel; the exact kill count; a refused menu sequence must close what it opened; the far line and open sky are not validated at night or in Color lighting live.

### Last part of the window, 03:02-03:09 (film claude_79)

The bridge task was extended by an agent to "a floor where there is none": a row over a gap with no water, and a stair (`rise=1`, two blocks a step) up a lip higher than my jump. All suites and the ocean rehearsal rerun by me before the game (3 of 6 seeds reach, 0 deaths).

| what | label | result |
|---|---|---|
| walk east again | K | 730 tiles in 74 s, ended "LEFT THE SURFACE" at the hillside as designed |
| stair at the hill's foot | U | first live use: 20 blocks in 40 s, "top reached"; I stood on the slope above the cave mouth under the open sky. The walk then climbed 30 tiles up the slope by itself |
| second lip, 30 tiles up | M | a lip of 4-5 tiles under a mud overhang: three jumps gained nothing. The second stair laid no block: the open-sky sense read the overhang as a roof and the stair walks back to the open sky first, 30 tiles west to the top of my first stair. Not changed tonight |
| bridge over a chasm | open | simulator only (chasms 9 and 30 wide crossed); no live try, the chasm is 330 tiles west |

State left, 03:09: the game is at its main menu, parked. The world was saved in daylight (noon set 03:05), god mode ON (read 02:33, not toggled after), spawn x1. In the world now: my dirt bridge over the desert lake, a dirt stair at the jungle hill's foot about 860 tiles east of spawn, torches in the hill's pocket. No death in the whole window.
