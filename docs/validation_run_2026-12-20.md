# First live validation of the loop: guarded retreat (20 Dec 2026, 17:41, film claude_14 + keys)

Purpose: validate the guarded retreat in the conditions it is for: night, a zombie beside me, 26 of 100 life.
Measure: tiles gained west, hits taken. Pass: alive after 60 s, 25+ tiles, at most one hit. Stop: death, 60 s, the player's mouse.

Result: FAILED. Two deaths (73, 74). Evidence before the run was verification only (stand-ins, films): all of it passed.

| Expected | Observed (film, key log, events) |
|---|---|
| first tick as the game is raised | the game ran 3.2 s before the first tick; first key at 5.0 s of film |
| ten ticks a second | about one: a look lasting .4 s lasted 1.1 s, every 3 s came every 6 s; one look + vitals costs .55 s |
| sword in hand, use held | digit 1 held 1.1 s, never again; no use at all in the key log; "guard broken" eleven times |
| 30 tiles west | I did move west (film) but the measure said -0.0 tiles: the position by sliding land does not hold live |
| a hit and a death are felt | none raised live; the same film replayed through the loop raises both: the live path differs |
| after a death nothing is sent | after the respawn the stances went on: Shift taps, standing still, second death |

Owners: the body (speed, senses live, item selection, position measure); my loop contract (it swallowed unreadable vitals in silence;
fixed after the run: no feeling for 5 ticks or ticks too slow = "senses lost" / "too slow" and freeze; every tick is traced).
Not yet found: why live vitals raised nothing. Next: the tick trace on a safe live look, before any other key is sent.
