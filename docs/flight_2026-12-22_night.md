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

| # | Min | Question | How | Measure and pass mark | If it does not pass |
|---|---|---|---|---|---|
| 1 | 7 | Does a walk end dry at a lake, by the body alone? | Three walks east into the lake from 10, 20 and 30 tiles back, sheet: when wet, hold; hold=back. | 3 of 3 end on dry ground and none says "done"; never more than 2 s in water (film). | Read the first trace row with wet=True against the film: sense or wiring. No fourth walk. |
| 2 | 5 | Does the holding state hold in the game? | Walk west 100 tiles with the same sheet and an "until" that has no line, set to turn true at 4 s. | Back at a marked safe place inside its budget, outcome checked, the game not paused. Walk ticks: 95th percentile under 0.2 s. | Note where it stopped and why; pause is the fallback. |
| 3 | 8 | Can I kill exactly 5? | Spawn x10 by day, guard stance, the kill counter and the pickup reader running; run until the counter's HIGH bound reaches 4 (stopping on the low bound can overshoot), then one at a time with a look, and the Gel in the bag as the hard check: slime kills lie between half the Gel gained and all of it. | Exactly 5 by the film. The counter's low..high bound contains the film's count at every kill. | The film gives the per-kill misses: that is the data the counter needs. |
| 4 | 5 | Does the ask in the loop work with a sword in hand? | Same swarm, the asker on (patrol and proposals). | A "named" reading for at least 3 creatures; time from on screen to named under 2 s in 9 of 10; the swing's side unchanged on film while the pointer is lent. | Asker off for the quiz; names by `live.py name` between runs, as at noon. |
| 5 | 2 | Does the game name a creature standing in the dark? | Midnight, spawn x10, one row sweep beyond my light. | An answer either way, from 20 stops or more. | None needed: it is knowledge. |
| 6 | 2 | Put back | Noon, god on, spawn x1, bag closed, parked. `powers.py` does it and reads it back (its first live use: in a safe moment). | State read by tool and by eye. | By hand with `menu_click.py`, as at noon. |

One minute is left unassigned. An experiment that runs over its minutes is cut, not extended: the next one starts on time.

## Stop rules

The clock, the player, or a reading I cannot explain twice in a row (then park and look once). Not: a failed experiment. God mode
stays on for the whole session; a death here would be a fault of the tools, and would be logged.

## What each result changes for the quiz

- Experiment 1 passes: I walk by sheet in the quiz. Fails: every walk is checked by a look before water, as at noon, and I say so.
- Experiment 2 passes: the unforeseen goes to the holding state. Fails: pause, as before.
- Experiment 3 passes: an exact count runs on the counter with looks only near the target. Fails: Gel as a lower bound and a look per kill from the half-way point.
- Experiment 4 passes: the sheet may use "when enemy". Fails: "when hit" only.

## After

Hit sheet first if I was hit. Film to mp4. Results into this file as a table, verification and validation apart. No push without
the player's word.
