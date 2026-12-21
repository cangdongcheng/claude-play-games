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

## Causes found offline (e0eb3c2), then two more live runs the same evening

Root cause of the unfelt deaths: preflight swapped the screen grab for its own single picture and never gave it back; the loop
looked at one frozen picture for 60 s (11 of 12 stored pictures are byte-identical). Ticks cost 0.8 s (now 11-13 ms offline).
The sword: digit 1 is the player's tenth slot; slots 1 and 2 are on the mouse side buttons (now read from the profile).

Contract changes by me after it: senses lost or too slow = freeze; every tick traced; parts gate live (guard and dig need
`select`); a miss names the part that owns it; the same break twice drops the stance; no order starts anything while frozen;
the mind may override the gate for one call with a logged reason.

| Run (film) | Purpose and pass mark | Observed | Verdict |
|---|---|---|---|
| select alone (claude_15), 18:01 | 9 of 10 selections light the right slot in 2 s | gap 0.03 s; sword lit: 1 of 1; then a hit 73 -> 61 was FELT and the loop froze as ordered | cut short at 1 try by the hit: conditions (night, graveyard) do not allow 10 tries |
| guarded retreat east (claude_16), 18:03, mind present, gate overridden once | 20+ tiles in 15 s, at most 2 hits | 145 ticks, median 0.10 s; first key 0.37 s; right held 15 s, swing held, Shift taps .4 s, jumps: several things at once; 3 hits in the first 5 s (62 -> 33), none in the last 10 s; 17.3 tiles by the measure; out of the graveyard, alive | FAILED the mark (3 hits, 17 tiles); first time the body did the player's retreat live |

Still wrong, seen in that run: "no slot lit" read 10 times (the hand refused); the light pulse showed "0% before, 0% during"
(the look gave no light where I ran); `go` said "blocked" after 17 tiles gained; life readings wobble by 2-5 points.
Validated live so far (night, enemies near): tick speed, start-up gap, senses (hit felt), one slot selection. Nothing holds at 9 of 10.

## Later the same evening: deaths 75 and 76 (films claude_17, claude_18)
- 75: after the escape I froze twice to look and decide; each restart began with enemies in contact and cost a hit within seconds
  (34 -> 16 at 1.7 s; 18 -> 0 at 3.8 s). The run task also jumped at every start (fixed: no jump while getting up to speed; the
  mind may forbid jumping: the player's knowledge that Demon Eyes are faster than I am; 3 of 5 hits came in the air).
- 76: one continuous run with me looking meanwhile. I chose "east, sword behind" from the earlier picture without a look after the
  respawn; the group was east. 8 hits in 18 s.
What held live in these runs: ticks at 0.10 s, start-up gap 0.2 s, every hit and death felt, several things at once, items by the
profile's bindings (sword; the mushroom key did not light its slot). What is missing: a reading of WHERE the enemies are (no
reader exists), so the guard points where I guessed; the light reader is wrong (the Shift tap does light, seen on film).
Stop rule reached (two deaths in ten minutes): no more live runs until the enemy reading exists and is scored on these films.

## While the player was at dinner (films claude_19, claude_20; death 77)
- The enemy reading (agent, 779e06e) does NOT hold on films: held-out 27 of 37 on "something within 6 tiles", 5 of 11 on its side. It stays unknown; the layer that looks tells the side.
- Verification fault found by a live gap: `wait --park` did not park (1c4f4e4). Every picture I "studied frozen" after a respawn today was of a running world.
- Validated live in the last run (night, dark, enemy near, told from a truly frozen picture): `go` 60 tiles west in 8 s, done on its own measure (1 of 5 live); 20 s without a hit on 5 life; guard held 22 s.
- Not validated: select x10 (2 of 2 so far), anything at 9 of 10.
- Missing, shown by the death: what the body does when its task ends while exposed; healing; the death text reader said "not slain" on the fading death screen.

## Evening, after the player's "don't be there" (films claude_21 to 24; death 78)
- Offline results, both failed their marks and are not used: the simulation misses held-out run claude_19 by 22x (d04da26); the cursor label from the player's play is a fight only 4 times in 40, and the life-bar reader gets the side 10 of 13 on held-out player_09 (2f05810).
- Live, validated (night, dark): `go` 60, 60 and 30 tiles done on its own measure (3 of 7 live); the idle order restarts a task; Shift tap under a held sword swing: .3-.4 s lit 4 of 6, .7 s lit 10 of 11; select 3 of 3; a hit and a death are felt within a second.
- Live, failed: guard (its side is a guess); the mind's look is slower than a flyer's kill (7 s).
- Faults found by gaps and fixed: `wait --park` did not park; the dark guard's torch check cost 1 s a tick; one missed tap blocked the legs; after a hit the dark guard refused the sword for 4 s.

## First daylight (films claude_24, claude_25), after respawn at dawn
- The player's hypothesis checked on film before going on: in the frame before each hit of deaths 76 and 78, the enemy was ahead of me and in touch while I held the move key into it, 11 of 14 times, sword pointed behind. Changed: guard points the way I travel, each hit turns it, `go` backs off .6 s after a hit and hops (stand-in tests only; not yet seen live).
- Live by day: `go` 80 tiles east out of the graveyard, no hit (4 of 8 live); slot selection: 7 real changes of slot, 7 right, .4-.6 s each (the board says 11 of 11, but 4 were "sword" when the sword was already lit: such a call must not count; open). Two hits by day from something small during the drill (100 -> 83); the standing order defended and left, `go` 30 tiles done.
- Pilot errors of mine in these runs: a check in my shell script matched the word "hit" in the orders list and ended a drill; I left the guard holding the hand during the next drill (the loop named it: "never got the hand (held by guard)", not counted). A drill must be a command with its own preconditions, not typed by hand.
- Could not leave the world: the Settings label on the death screen did not open by mouse (3 tries), and Escape is not mine to press.

## Daylight, part 2 (films claude_26 to claude_31): slimes, the first live digs
- Scene memory from the Shift tap (agent): fails its held-out score (ground ahead 15 of 19, nearest thing 11 of 20), so the reading stays unknown and nothing uses it.
- `terraria/core/hits.py` made (agent, self-test rerun by me). First use, film claude_27: 4 hits, all standing with no swing: a green slime hopping on me during a dig drill I had started with the guard dropped and a slime in view. Pilot error, mine.
- Guard by day against slimes seen on a frozen picture, side told: 4 runs, 3 slimes gone at 1 hit taken in all (blue slime 25/25 on film, then a low life bar, then gone; coin pickup text on me twice; the Guide is 110 tiles away and in no frame). Not counted as proven kills by reading: only by my eye on film.
- Dig, live for the first time. Two faults found from pictures, both mine, both fixed: (1) the smart cursor's box was looked for with the sword in hand (the box shows only for a tool); (2) the box test counted every yellowish change near me, and by day the scenery made more change than the box: a dig with the smart cursor ON (box in the picture) was refused twice. The test now looks for the box itself (1 picture with, 4 without: right on all 5).
  After that: 10 digs done of 12 on the unit's own measure (the patch ahead changed), each .4-2.4 s.
- The 2 misses: straight down digs one column, and I am two wide, so I stood on the rim; leaning west showed no box at all while use was held. The player: "if there is wood or tree on top of the block you want to dig you just cannot dig it"; the film shows a trunk on that block. Stepping into the pit and digging down / leaning east: 4 of 4, but the pit grew wide and I sank about one tile. So "the patch changed" does not mean "I went down": the measure for going down is not built.
- Open: no unit places blocks, so no roof and no shelter yet; about 6 real minutes of daylight are left (the game is frozen).

## Daylight, part 3 (films claude_32 to claude_35): toward the caves, death 79
- The player: caves before a shelter; a shelter only if quick. The roof task was dropped; `descend` and the went-down reading `y()` were built offline (agent; y: +1.97 tiles on claude_31, within .01 on claude_30; not used live yet, not reviewed by me yet).
- Hit sheet, claude_32 (3 hits in 9 s, all while moving east with the swing held): hit 1, I jumped out of my pit onto a slime that was in the picture before I started (mine); hits 2-3, the guard's turn-on-a-hit pointed the sword behind while I walked into the same slime again. Seen live for the first time: the back-off (move key reversed after hit 2) and the hop (after hit 3). Changed: on the move the guard stays ahead on a hit; `go` backs off, stands 2.5 s for the guard, then goes on (`fight=0` to flee). Stand-in tests only.
- Standing guard against slimes seen on a frozen picture: 7 runs today, about 6 slimes gone, 4 hits taken. Hits in the first tick of a loop are not reported as hits (the first life reading is the baseline): open.
- Found my own old shaft about 120 tiles east of spawn (torches, tombstone: my traces). Misread twice from a small picture: "roofed at the top" (it was open: the brown was back wall; the dig's refusal there was right), then "the floor is where the torch is".
- My bug, live: `fight` was added to `go`'s start but not to its other two methods: the loop ended on the error and froze the game (the safe way). Test added: every setting through all three.
- The box test missed a dim box in the shaded shaft (level fitted to one bright picture): two digs refused while slimes hit me. Level lowered; right on 2 pictures with a box, 8 without. Still fitted on few pictures: open.
- Quick Heal: no outcome (36 -> 36) with 2 mushrooms in the bar. Cause not found.
- Death 79: opened my old roof and dropped; 40 fall damage at 22 life. The floor was not in the picture.
- Counts so far live: go 8 done of 12; select 7 real of 7; dig 11 of 13 on its own measure (which is not "went down"); heal 0 of 1.

## Daylight, part 4 (films claude_36 to claude_38): back to the shaft, underground
- Quick Heal's cause found in the tick trace: the key was held in 0 of 10 ticks (the .1 s window ran from `before()`, the first tick came later). Fixed with a test; not yet tried live again.
- From spawn to the shaft: 5 legs east (60, 60, 45, 30, 7 tiles by `go`'s own count), a frozen picture between legs: no hit on the first four. `go`'s count runs high: "60 tiles" was about 40 by landmarks. Open.
- Stand-and-fight after a hit on the move, first time live: 2 hits on the last leg, then loot text behind me (37 copper, Gel 4) and the leg finished. One run; no count yet.
- My order errors: `jump=never` on a path with a 2-tile step (no outcome, named by the unit); the claim that my old roof was open under me (I stood on it twice).
- `descend`, first live run, inside the shaft with the floor in the picture: 3 tiles asked, +3.0 by its own reading in 2.2 s, and the picture shows me 3 tiles lower. 1 of 1.
- Where I am: inside my old shaft, about 16 tiles under the surface, 96 life, by day, the game frozen. `go` live 12 done of 17.

## Dusk (films claude_39 to claude_42): out of the shaft by a stair
- The player: the shaft was not worth it; caves are found from the surface; rope or don't drop; a one-tile ledge holds me (cases.md, case 12).
- New unit `tunnel` (walk while digging the way I point; Go's legs and measure, Dig's hand order). 5 live runs: (1) refused, the box stood on one tile both ways and the unit told me only after its whole budget, 39 s (fixed: at once; a box that vanishes on the Ctrl tap counts as on); (2) dug 8 tiles of stair, then the light rule held the jump key in the dark; (3) refused, the smart cursor check came before the first lit look; (4) refused, no box seen in the dark; (5) with the light pulse first and the smart cursor told as on with a logged reason: done, +12.9 tiles in 30 s, out on the surface. 1 done of 5; each miss had its own named cause.
- At the exit: 3 hits in 10 s from a winged slime while I stood idle with no guard (the idle order was "carry on": mine). A hit in the first tick of a loop is still not reported (life 70 -> 61 with no hit event): open, seen 4 times today.
- State: on the surface at the tunnel mouth about 135 tiles east of spawn, dusk, 61 life, the game frozen. No cave found, no shelter but the stair itself.

## Night, offline: first gap test of the L0/L1 simulation (no live play; the player stopped play for today)
- An agent built the run table (74 live task runs today), `world.py` (body + smart cursor rules, the real loop and units on it) and `sim_gap.py`. Its self-test passes when I run it.
- Verdict by its own report, read by me line by line: neither level passes. L0 held-out: outcome right 7 of 8, time within 25 % 3 of 7. L1 held-out: outcome right 3 of 5. n under 10 in both.
- My review found an error of MINE under it: my brief said a tile is about 21 px. It is 16 px (config.json Zoom 1.0; a tree trunk 16 px wide; my body 45 px tall in `20261220_211812_look.png`). The agent read all terrain on a 21 px grid and modelled my distance reading as 1.31x too large. Both are wrong; the first gap table is not to be used. Redo ordered: 16 px, terrain re-read, more rows from the films, reader faults counted apart from physics.
- Kept from the first pass: most L1 "outcome wrong" rows were the smart cursor's box not seen live (a reader's fault, not digging physics); short walks take .6-.8 s longer live than simulated (a constant, not yet located).
- A number I passed on without measuring it cost one agent run. Rule already mine ("nothing said as fact before checked"): it holds for briefs too.
- Fixed (verified by stand-in only, not yet seen live): a hit in the gap before a run's first tick was never reported (the fight table found it in film claude_45: 66 -> 59 at .1 s, no hit event). A live run now starts from the life the last run ended with (`last_life.json`, ignored after 20 minutes), so its first reading can be a hit.
- Enemy data, first pass (agent, by eye; my check of contact damage on the events agrees: median 9, n 26): 42 fights in `guard_runs.json` (22 tune, 20 held-out) with starts read from film. Slime movement n = 2-3: too few; a tracker pass is running.

## Night, offline: L0/L1 second pass (16 px tile), read by me line by line (`terraria/core/runs/sim_gap_L0_L1.txt`)
- Verification: `world.py selftest` passes when I run it; the real loop and units run on it unchanged.
- Validation, L0 (walks): held-out 8 rows: outcome right 8 of 8, time within 25 % 7 of 7. By my own mark (8 of 10) n is 2 short: NOT PASSED, close.
- Validation, L1 (digs): held-out 1 row. NOT PASSED: no data. On tune rows: outcome 9 of 11, time within 25 % 4 of 9 (diagonal digs take .8-1.2 s live against .6 simulated; two digs done in the simulation had no outcome live: which foot `down` digs is not known).
- 13 rows were reader faults (the smart cursor's box not seen, a frozen grab), counted apart: more than a third of all dig and tunnel rows. The digging itself is not what fails most; seeing the box is.
- Limits I see in this test: terrain was read by eye by an agent that could see each run's outcome (not blind); 38 rows have no readable start; `descend` has no usable row.
- What the simulations need from the next live session (a drill, by day, on flat ground, recorder on): 2+ walks over a step or a pit; about 10 digs with a picture before and after each (down, down_east, down_west, noting which column went); 3 descends from a visible start. Until then neither level answers questions.

## Night, offline: the first coordination measure (`terraria/core/handoffs.py`, counts from today's tick traces; no opinion in it)
54 loop runs, 1159 s of play, 89 hits (the same 89 the events hold).

| Who held the body | seconds | share | hits | hits a minute |
|---|---|---|---|---|
| a task with the guard up | 215 | 19 % | 31 | 8.6 |
| a task, no guard | 158 | 14 % | 5 | 1.9 |
| the guard alone (standing guard, chosen) | 451 | 39 % | 33 | 4.4 |
| nobody (no task, no guard) | 336 | 29 % | 20 | 3.6 |

- 304 of the 336 "nobody" seconds came after a task ended inside a run: a handoff nobody took. 19 hits fell there: 21 % of the day's hits, in 26 % of its time, with every unit having met its own prediction. This is the coordination residual, measured for the first time.
- The rates are not causes: the guard is up where enemies are (the night swarm runs), a bare task is the daytime walk.
- A unit kept off a channel another held: 4 times.
- What it points at (not built): a run's time is set by me in seconds, the task ends earlier, and the idle order was "carry on". Either the idle order raises the guard, or a task carries its successor ("then"), or the run ends when its task does. To be chosen and tried at the next live session; the measure above is its before-number.

## Night, offline: enemy numbers, the tracker, and a cross-check with the wiki
- The slime tracker fails its own check by eye (2 slimes in 15 tracked blobs). Kept from it: hop events only, n 9: in the air 1.33 s, 7.7 tiles long, 3.6 high, 2.5 s on the ground before a hop, toward me 8 of 9. Sword reach, how far the sword throws a slime, and contact distance (n 4) are still not measured. This is the fourth build that fails at seeing enemies (reader, first simulation, Shift-tap memory, tracker): the same missing ability, now blocking a simulation level as well as play.
- I read the game's wiki for what it documents (kept in `foes_calib.json` under `wiki_2026_12_20`, marked as documented, not measured). Agreements: sword 7 x 1.1 = 7.7 against my measured 8; invincibility .67 s against my shortest gap .73 s; fall rule (25 tiles free, 10 a tile). Hits per kill can be derived (green 2, blue and present slimes 3-4).
- One disagreement, found by the cross-check and then measured on film by me (ground slide, phase correlation): my DISTANCE reading is right (80.1 and 30.0 tiles by my body, 80.6 and 33.2 by the film: the "60 was about 40" worry was my bad eye for landmarks), but my sustained SPEED on one walk was 5.5-6.3 tiles/s with the key down 98 % of the time, against 11 documented, 10.7 for the player, and 10.1 in another walk of mine. Cause not found (a sword-swing clock I tried gave no reading). Candidates: the game runs slower than real time under my loop (a grab takes 95 ms) and the recorder; terrain. The L0 simulation's run speed 7.72 fits my walks on average without the cause being known: to be split at the next live session (flat ground, 5 s, with and without the recorder, with and without swinging).

## Night, offline: L2 (one slime against my sword), first two passes, and my review of its misses
- Built by an agent: `foes.py` (slimes on the L0/L1 world, the real loop on it) and `sim_gap_L2.py` on the 42 fights of `guard_runs.json`. Only 10 fights are usable (4 tune, 6 held-out): 8 are night fights, 6 have a slime arriving mid-run (L3), 6 are trivial, the rest unreadable or excluded.
- Verdict after the second pass (tracked hops n 9, hits per kill from the wiki): NOT USABLE. Held-out 4 of 6 in band; 6 numbers still unmeasured (sword reach side and up, how far the sword throws a slime and for how long, the slime's width and height).
- The agent called three misses unexplained (the simulated sword kills a slime that hit me on film). I checked each against my events before accepting that:
  - Run 710 (4 hits observed, 1 simulated): the simulation replayed "dig and guard for 75 s". The events say: guard for 32.8 s, then I dropped it, the dig failed on the smart cursor check, and nobody held the body for 35 s; four hits fell there. The scenario given to the simulation was not what I did.
  - Run 1197 (1 hit at 0.1 s): a slime was touching me at the start and I had the pick in hand from the tunnel; the simulation started me with the sword out.
  - Run 1099 (2 hits walking into a slime with the guard up, 0 simulated): the simulated sword is a box that is always there; a real swing is an arc that is in front of me only part of the time. Open, and it is the player's contact-damage point from this afternoon, now as a number the simulation lacks.
- Two of the three are the handoff fault again (bare body, wrong thing in hand), reached this time from the simulation side. Third pass ordered: replay the timed commands from the events, start with the item I really held, the sword as a swept arc measured by eye on film.
- Walking speed, one more piece of evidence (not proof, two conditions only): during the slow walk (19:21, about 6 tiles/s) my loop's own tick took .145 s (grab 90 ms) and the recorder fell to 25 pictures a second; during the faster walks at 20:49-20:50 (7-8.5 tiles/s with start-up) the tick took .11 s (grab 70 ms). A loaded machine and a slower game go together here. If the game does run slower than real time under my load, every number I measure in seconds (hop times, swing period .42 s against the documented .33 s) is stretched by the same factor on that run, and the factor changes from run to run.

## Night, offline: L2 third pass, and the state of the levels
- Third pass (timed replay of my commands, the real start item, the sword as an arc measured by eye on film): held-out 5 of 6 in band, tune 3 of 3; two numbers still unmeasured (how far and how long my sword throws a slime). Verdict stays NOT USABLE. `foes.py selftest` passes when I run it.
- My review: the band test cannot tell this simulation from a guess of "0 to 2 hits" (which scores 6 of 6). The pass mark is amended in `docs/sim_levels_2026-12-20.md`: beat a null guess on life lost and kill-or-not per fight.
- Run 710's later hits came from a slime that arrived (read on film by the agent): the fight table's "kills 0" for it was wrong; the row moved to L3.
- Sword arc by eye (n 3 swings): in front at body height 36 % of the swing, overhead 36 %, behind 23 %; reach 3 front, 3 behind, 3.5 up; period .433 s.
- State table and what the next live session must supply: `docs/sim_levels_2026-12-20.md`, "State at the end of 20 Dec".

## 23:10-23:14, live: the game-speed test (the first item of the drill)
Purpose: does the game run slower than real time under my load. Measure: the period of my held sword swing (documented 20 ticks = .333 s at full speed), read by `terraria/core/speed_probe.py` (self-test passes; on film claude_28 it reads .428 s where the swing was timed by eye at .433). Standing guard at the stair mouth, 9 s a run, loop at 10 ticks a second in all four.

| Run | Recorder | Swing period | Game speed | Read from |
|---|---|---|---|---|
| A1 | on | .430 / .446 s | 0.75-0.78 | film claude_46 (two windows) |
| A2 | off | .329-.331 s | 1.0 | the live probe (four windows) |
| A1b | on | .398 / .366 s | 0.84-0.91 | film claude_47 (two windows; a hit in this run) |
| A2b | off | .331 s | 1.0 | the live probe (one window of four; the others gave no reading) |

- With the recorder off the game runs at full speed with my loop going; with the recorder on it ran at 0.75-0.91 here, and at 0.55-0.78 on today's earlier films (claude_27, 28, 45 by the same estimate). The recorder slows the game, by an amount that changes from run to run. My loop at 10 a second does not.
- Limits: 2 runs each way; the live probe gave no reading with the recorder on (so on/off are read by two instruments, checked against each other only on claude_28); the 3-a-second loop condition was not run (not needed: 10 a second already gives full speed).
- What follows: every time I measured on today's films is in slowed game time (hop times, swing period, walking speed 5.5-8.7 tiles/s against 11, the "0.6-0.8 s longer" short walks). The rule "never play live without the recorder" trades fidelity for a record; the recorder needs to become lighter, and every run needs its own game-speed number (the swing gives one whenever I swing). The simulations should count in game ticks.
- One hit in A1b (60 -> 49), reported by the loop. Life 73 at the end (a heart picked up).

## 23:15-23:27, live: the dig drill at dusk, and death 80
Recorder off for the calibration rows (true game speed), a frozen picture before and after each (`terraria/core/runs/drill_20261220.txt`).
- Digs: 4 of 4 done (down, down, down_east, down_west). Three hits fell during the fourth: a present slime landed on me while the pick was in my hand and no guard was up.
- Descends: 3 done (4.9 tiles in 8.1 s; 3.9 in 6.6 s; 3.0 in 3.9 s), 2 refused before them by the smart cursor check in the dark shaft. Fixed at the root and committed: what was seen about the smart cursor is kept across runs, and a dig's own miss forgets it (stand-in cases pass; seen working live in the two descends after it).
- Fights from a frozen picture with the slime in it: 3 (blue slime 7 tiles east: gone, 0 hits; present slime above my pit: 1 run, not gone; two slimes west: one gone, 0 hits). Films claude_48 to claude_51.
- Heal: 1 of 1 live (26 -> 42, .2 s after the low order): the first time it has worked live.
- Death 80 at 23:27: I held the bottom of my open 14-tile shaft at night; zombies and a slime fell in on me (deaths.md). The drill's daytime items (walks over a step, more digs by light, single-slime fights standing and walking past) were not run: the night came first.
- Not done and mine: a block-placing unit (a roof); a lighter recorder; a stop rule in every unattended stretch.
- State: the game frozen on my death, night, Claude 4 will respawn at spawn when the game next runs.

## 23:30-23:45, offline: a lighter recorder (the game stayed frozen)
The user: the recorder must stay on for troubleshooting; make it not slow the game. Measured with `terraria/core/rec_bench.py` on the screen as it was (no key, the game never raised).

Where the load was (this laptop: Ryzen 7 5850U, ONE integrated graphics chip for the game, the screen copy and the film):
| | CPU (share of one core) | screen copies | my loop's grab |
|---|---|---|---|
| old recorder (30 a second) + my loop's own screen copy (10 a second) | 0.95 + 0.40 = 1.35 | two (the recorder's, and GDI BitBlt in the loop) | 64 ms median, 80 ms p90 |
| light recorder (15 a second) + my loop reading its pictures | 0.25 + 0.14 = 0.39 | one | 12 ms median, 14 ms p90 |
Stage by stage, old: the download of the whole screen is cheap (9 % of a core at 30 a second); the shrink was the cost (two numpy copies + bicubic to yuv420p, 40 %), then the encoder's own conversion from yuv420p.

What changed:
- `terraria/watch_player.py`, `light=True` (my films only, `core/film_me.py`; the player's own recorder is as it was): 15 pictures a second, one fast shrink straight to nv12 (the encoder's own format), the Windows pointer not drawn. The same film size (1280 x 720), times in ms, the same keys file.
- `terraria/shared_frame.py`: the recorder puts its newest unshrunk picture into shared memory while my loop asks; `terra_io.grab` takes it from there when it is fresh (at most 0.15 s old, the size the game has now, never torn), otherwise copies the screen itself as before. `CPG_NO_SHARED_FRAME=1` switches it off; `FILM_ME_OLD=1` films the old way.
- `core/speed_probe.py` keeps its own screen copies (`own=True`): a clock must not count the recorder's 15 pictures.

Verification (offline): `shared_frame.py selftest` ALL OK (no recorder, stale, torn, wrong size, strided); the recorder's picture against my own copy on the frozen screen: 99.998 % of pixels equal, which is closer than two of my own copies 0.03 s apart (99.955 %: the screen itself moves); the real `film_me.py` starts, waits for the game and stops clean; loop, loop_test stand and replay, live, speed_probe, handoffs self-tests ALL OK.

Tried and not possible on this chip: shrinking on the graphics chip (scale_d3d11: "Could not create the texture"; vpp_amf: not supported) and feeding the encoder straight from the chip (PyAV gives the encoder no device).

NOT validated: that the game now runs at full speed with the recorder on. That needs the game running: the sword-swing clock (0.33 s = full speed), about 10 s each with the light recorder + loop, and with the old one for comparison. Also unmeasured: the graphics chip's own load (only CPU and the number of screen copies were measured), and how old the shared picture is when my loop reads it (at most 0.15 s by rule; at 15 a second about 0.03-0.08 s expected).

Also from tonight's drill pictures (looked at myself, d1 and d2): pointing straight down and holding for 2.5 s sank me one whole tile across my two-tile width, twice. So `descend`'s left-right pointer (down, down_east, down_west) is not needed for the width, as the user saw; not changed yet (no live play today).

## 23:46-23:59, offline: the dig-down reworked (the game stayed frozen)
The user's two notes: "you don't point it directly downwards and hold still. You sort of swing left and right. This actually slows you down", and "be mindful of standing between 2 bricks to dig down efficiently, not 3 because character is 2 tiles wide where you can stand on 3 together at same time".

What tonight's drill pictures show (looked at myself, 1920 x 1080, one tile = 16 px):
- The smart cursor's box is 20 x 20 px: its tile plus 2 px on every side (7 pictures, always 20 wide, places 16 px apart). So the box gives the tile grid to the pixel.
- My body is the middle of the picture and 20 px wide: a tile's top sat exactly 21 px under my centre (half my 42 px height), and a wall tile's edge exactly 10 px beside it (d4, me against the wall). So I rest on two tiles unless my centre is within 2 px of a tile's middle (4 px of every 16): then on three.
- In all 7 pictures I stood on two tiles (a tile edge 3 px east of my centre). `down` held on its own sank me one whole tile across both, twice (d1, d2); the box sat under the west foot once and the east foot once.
- Not in the data: how fast straight-down alone digs (the single digs end on the first change), and what the side pointers took (not in the tick traces; an agent read wall tiles by eye, not checked by me).

What changed:
- `units.footing(frame)`: two tiles or three, from the box; None when the box is not seen. On three it says which way is shorter onto two and by how many px.
- `holds.Descend`: item to hand, smart cursor confirmed, then the footing is read (pointer straight down, tool not used, .3 s); on three tiles one .2 s step the short way and read again (at most two steps); then the pointer STRAIGHT DOWN and my legs still. The sides are tried only after 2.5 s straight down with no change, once each. The done event says the footing, the steps and how often the sides were used.
- `world.py` (the L1 simulation): `down` now takes the higher of the tiles under both feet, so holding it sinks me; the old rule (east foot only, no sink) is what the pictures contradict. The three-tile case is not simulated (the simulated body is exactly two columns).

Verification: stand-in cases pass (two tiles: straight down all the way, legs still; three: one step, nothing dug meanwhile, read again; still three after two steps: digs as it stands; box not seen: no step; never sinking: 2.5 s straight down first, then each side, no outcome in 4.2 s; a hit lets go); the footing reader on made pictures and on tonight's 7 real ones; loop, loop_test stand and replay, live, world, foes self-tests ALL OK. Gap test rerun: the three live dig-downs now come out "done" in the simulation too (time within 25 % for 2 of 3), but those three were dug live by the OLD left-right unit: the new unit has no live row.

NOT validated, owed at the next live session the user opens (by day, with a reason to dig):
- the rate: straight down on two tiles against tonight's 0.6-0.8 tiles a second with the left-right pointer (recorder state noted);
- the .2 s step: how many px it moves me (expected a few; the reader checks after it);
- the footing read live, and a start on three tiles (none seen yet).

## 21 Dec 00:26-00:30, offline: two stop rules in the loop (owed since death 80)
Both are general (no scenario named) and both are defaults that an explicit order can replace:
- **"hits"**: 3 hits within 15 s (`orders["hits_at"]`) is its own event. Its order is its own too; with none, the loop freezes and I look. "hit: carry on" covers one hit, never a row of them. Replayed on death 80's hit times (79.7, 89.3, 91.7 s...): frozen at the third hit, life 56, 16 s before the death.
- **bare after a task**: a task ended, no guard is up and there is no order for "idle": freeze, do not stand (the handoff count of 20 Dec: 304 bare seconds after a task had ended, 19 hits in them). A run that never had a task (stances only) is only told, as before.
My own run scripts had switched the protections off ("idle": carry on; "low": carry on): removed; "low" now heals.
Verification: loop self-test cases 15 and 16 (task over and bare: frozen; with a guard: not; three hits in 15 s under "carry on": frozen at the third; with an order for "hits": that order; four hits far apart: never "hits"); all other self-tests ALL OK. Not validated live.

## 21 Dec 00:17-00:36, offline: the game's speed on every film of 20 Dec, and the gap tests in game seconds
Made by an agent (`terraria/core/game_speed.py`, commits 2d02c1f and b9d16d1); checked by me: its self-test passes, the readings file gives the same numbers, the two speed-test films agree with my own readings of 23:10 (claude_46: periods .41-.49 s against my .430/.446; claude_47: .36-.40 against .398/.366).
- 368 sword-swing readings on 20 of 52 films: the game ran at a median **0.68** of full speed while I filmed (quartiles 0.54 / 0.68 / 0.85, range 0.50-0.95; none above 1.03). So a second on yesterday's films was about two thirds of a game second.
- It changes INSIDE a run (claude_27: 0.81 -> 0.55 in about 25 s): a per-run number is weak; only 13 task rows have readings inside the run, 17 more within 60 s, 9 are recorder-off rows at 1.0; 27 of 42 fights.
- No readings where I did not swing (films 14-23, 26, 31, 40-43, 52).
- Gap tests in game seconds (observed x speed against simulated; verdicts unchanged, nothing refitted): L0 walks game/sim median 0.75 (0.56-0.91, n 9); L1 digs 0.65 (n 2); L2 fights in band 3 of 3 tune, 4 of 6 held-out (5 of 6 in real time).
- Reading: the simulation's time numbers (run speed 7.72 tiles/s, lags, dig seconds) were fitted in slowed time, so its world is too slow by about a quarter to a third. The correction is NOT a factor from these weak per-run speeds: it is a direct measurement at true speed. The first such film exists since tonight: the player's own play (player_10, light recorder, game at 0.96-1.00), with running, jumps and a dig in it.
- One clock so far (the sword). Independent ones to cross-check it, none tried yet: jump air time (already on film, mine and the player's), the game's own frame counter, the sun's travel across the sky.

## 21 Dec 00:40-00:57, offline: a second, independent clock for the game's speed (the game's own timer)
The player switched the game's timer on: "53fps 53ups (2) (70%)", bottom left. ups = game updates a second, 60 = full speed.
- `terraria/core/ups.py`: reads fps and ups off a 1920 x 1080 picture (about 5 ms). Digits learned from 240 digits copied from the screen while the player played. Verification: 12 corners read by eye match; 60 of 60 samples read; text off, another picture size, or something drawn over any part of the text gives None, never a wrong number. Not yet seen: three-digit numbers, a number under 10, the text over a bright background.
- `bodies.py`: my loop reads it once a second into every tick's trace (`ups`, `fps`), so each run of mine carries the game's speed from now on, also where I do not swing.
- `ups.py log MINUTES OUT`: one reading a second with the clock. Running beside the player's film since 00:55:30 (`player_10_ups.jsonl`).
- First reading, NOT yet explained: the player's own game with the light recorder at 30 a second shows a median of 54-55 ups (0.90-0.92), dips to 41-44, in two samples of a minute. The sword clock on the same film gave 0.96-1.00 at 127-144 s. Either the speed differs by scene or the clocks disagree: to settle on the same seconds of film, and against a stretch with no recorder at all (the baseline of this laptop is unknown).

## 21 Dec 00:55-01:24, the timer's log beside the player's own play (they play, I only read the corner)
- The reader refused 61 (the counter shows it often): 453 of 1400 seconds went unread and made the game look slower than it was. Fixed (93454f3), three 61 pictures added to the self-test. All 22 unread pictures looked at were 61; the unread seconds of the first log are TAKEN as 61 below.
- Light recorder at 30 a second, 00:55-01:19, 1400 s of play: median 60 ups, 58+ in 80 % of seconds, under 50 in 7 %, mean speed **0.96**. Agrees with the sword clock on the same film's first minutes (0.96-1.00): two independent clocks, same answer.
- No recorder, 01:20:56-01:23:54, 137 s, fixed reader, all read: median 60, 58+ in 97 %, never under 50, mean speed **0.996**. Short and one scene only: the baseline is not settled by it.
- Second film: player_11 from 01:23:57 (light, 60 min), `player_11_ups.jsonl` beside it with the fixed reader.

## 21 Dec 01:24-02:24, the timer's log beside the player's second hour (player_11)
- Light recorder at 30 a second, 3513 s in front, 92 % of seconds read (the unread 8 % not looked at yet): median 58 ups, 58+ in 56 % of seconds, under 50 in 12 %, mean speed **0.94**.
- By 5 minutes: 0.87, 0.83, 0.96, 0.93, 0.94, 0.93, 0.98, 0.95, 0.97, 0.96, 0.97, 0.95. The two slow blocks (01:24-01:34) are the time my agent decoded player_10 "at low load" (01:26-01:38, one process, below-normal priority, key pictures mostly). So my throttled film reading still cost the player's game about a tenth of its speed. Rule from it: no film decoding while they play, throttled or not; and any background work of mine is checked against this number, not against a CPU share.
- Without those ten minutes the hour is at about 0.95, as the first hour (0.96).

## 21 Dec 03:18-03:32, offline: L2 numbers from the player's film (an agent; commit eeaf122; not checked by me beyond its self-tests)
- The two placeholders are measured, weakly: a slime thrown by one Wooden Sword hit: median 2.7 tiles (0.6-3.5) over 0.3 s (0.15-0.55), **n 3, one fight** (player_10, 126.9-131.1 s). Placeholders left: 0.
- Hits to kill: 4 (n 1 each for two kinds); sword damage median 6 (5-7, n 8); a blue slime did 6, 7, 7 to the player.
- L2 replay of my fights: tune 2 of 3 (was 3 of 3 with the throw tuned to 1.0), held-out 5 of 6 (unchanged), in game time 5 of 6 (was 4). Verdict of the script: n too small to pass (10 held-out rows needed). **L2 is still not validated.**
- The human against one slime by day: 4.2 s, use held throughout, no walking, no jump, no hit taken (n 1).

## L0 recalibrated in true time from the player's film (recorded 04:28, 21 Dec; agent's work, commit 632a3b6; checks below by me)
Source: player_10, film seconds 0-1800 (game at about full speed there: the sword swing reads 0.335 s, n 6, against 0.333).
| Number | Was (my films, slowed game) | Now | n | Range | Cross-check |
|---|---|---|---|---|---|
| run speed, tiles/s | 7.72 | **11.48** | 49 windows | 6.0-13.0 (IQR 11.1-11.7) | wiki, read 20 Dec: 11; and 7.72 / 11.48 = 0.67, the slowdown measured on my films (median 0.68) |
| jump height, tiles | 5.0 | **6.13** | 56 | 5.1-10.3 | wiki: 6.12 |
| time to full speed, s | 0.62 | 0.62 | 6 | 0.52-0.68 | |
| jump length, tiles | 8.83 | 10.24 | derived (run speed x air time 0.892 s, n 4), not measured | | |
| dig, dirt, Copper Pickaxe | 0.6 s a tile | 0.556 s a tile (7 rows at 1.113 s) | 1 dig | | not changed in the file |
Not changed: start lag (cannot be read from a film of someone else's keys), legs response (film suggests 0.03 s against 0.16). Not measurable there: a fall of a second or more, stone.
**Verification after it (run by me):** `world.py selftest` ALL OK (flat 20 tiles in 2.5 s, was 3.3), `loop.py`, `loop_test.py stand`, `loop_test.py replay`, `scenario.py selftest` ALL OK. **`foes.py selftest` FAILS** (case 2: a slime touches me before my sword touches it).
**Gap against my own filmed walks, in game time:** all rows median game/sim 0.75 -> **0.99** (0.73-1.25, n 9; within 25 %: 3 of 8 -> 6 of 8); held-out rows only: 0.79 -> 0.95 (5 of 7). Digs (L1) not improved: 0.65 (n 2), 0.77 (n 6): the dig time was not changed.

**What the failing self-test tells: the levels are now in two time bases.** The body is in true time. The slime (hop air time, ground time between hops, my swing 0.4 s, the no-hit gap) was measured on my slowed films in film seconds, and its hops rise and fall with the body's gravity, which the new jump numbers doubled (30.6 -> 61.6 tiles/s2; the player's falls fitted 85, n 7; the game's own is about 90 as far as I know). So the slime now hops quicker than its own measured air time and beats the sword.
Consequences:
- Everything I ran in the scenario and one-enemy simulations tonight ran before 04:26 in the OLD numbers: one time base (the slowed game's), so the comparisons between my options stand as they were recorded, in a world about a third slower than the real one.
- From 04:26 no one-enemy or scenario result is to be trusted until the slime, the sword and the no-hit gap are converted to game time with each source film's own speed (`game_speed.json`). That is the next piece of work at L2; then the L2 gap test again, then the scenario comparisons again.
- The lesson for the method: a calibration number carries its time base with it (film seconds at what game speed), or it cannot be combined with another.
