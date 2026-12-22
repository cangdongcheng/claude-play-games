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
