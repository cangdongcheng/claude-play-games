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

## Causes found offline (same evening)

1. **One picture for 60 s.** `game.Game()` (preflight) sets `terra_io.grab` to a crop of its own single picture and `close()` never
   gave it back; `LiveEyes.frame` called `terra_io.grab`. All 11 live pictures of the run are byte-identical (life 20, lit 7). The
   film shows the run (hits at 1.2 and 8.9 s, death 11.9 s; respawn, death 33.7 s). Fixed: `terra_io.screen_grab`; `Game.close`
   restores the grab and stops its camera; the body raises "picture has not changed for 1 s" -> the loop's "senses lost".
   look 26.2 (17:39) and preflight 20 (17:41, after the "12" hit during the 3.2 s gap) are two moments, not one screen; the hearts
   reader also reads any life under 20 as 20 (the reddest heart is its own reference).
2. **Slow**: the names reader (hotbar templates, .2-.3 s) in every sweep, a second full sweep in `vitals()` (time.time() never equals
   the look's time), told/score files read on every reading, PNGs written inside the tick, preflight's camera thread left running.
   Stored live pictures: about .8 s a tick before, 11-13 ms now (+ the live grab, not measurable offline).
3. **Sword**: the player's profile binds slot 1 to a side button and digit 1 to slot 10. Digit 1 lit slot 10 (film 5.2 s), the
   stale picture said lit 7, so keymap.json learned "1: none" (a false lesson, still in the file) and the wheel turned one notch a
   tick: slot 1 was lit at 6.3 s and passed. Now: HotbarN bindings first (side buttons through gamepad.xbutton), keymap and wheel
   only as fallback, never learning from a stale picture.
4. **-0.0 tiles**: the stale picture, and `player.Feel` drops picture pairs more than .5 s apart (1 s ticks). On the film at 10 Hz
   the sliding land reads -19 tiles west in 3.5 s.
5. Confirmed: no death felt (1), so nothing froze. Replayed at 10 Hz the loop freezes at the death and sends nothing after.
6. Preflight now runs while the game is parked; raising is the last step (no .3 s sleep), the in-front check after it.
7. `stop_line` uses `reading` for a LoopBody.

Validation still open (live only): the grab at 10 Hz, preflight on a parked game (ddagrab frames of a still screen), the side
button through the game, the 0.3 s gap.
