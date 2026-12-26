# The one live path: `terraria/core/live.py`

Two layers, one narrow interface. Fast code: units on the spine (`spine.py`, `units.py`), readings by name (`readers.py`).
The pilot (a model that looks): picks the unit, looks, tells readings, reflects on misses. Only `live.py` sends keys
(`gamepad.py` refuses any other program; `menu_click.py`, `freeze.py` excepted). Escape is never pressed.
Commands from `terraria\core`, python = `..\..\.venv\Scripts\python.exe -X utf8`. Add `--front --park` to key calls, `--park` to
`wait` and `look`, `--front` to `loop`. A flag a command does not honour is an error naming the commands that do (`live.HONOURS`).

## The interface (one call = one program = one unit)
| call | keys? | what |
|---|---|---|
| `do UNIT key=value ... [--tell NAME JSON]` | YES | one unit through `spine.Run` (live): expected, seen, result, owner of the fix, picture, board line |
| `seq FILE [--tell NAME JSON] [--for-seconds 60]` | YES | several `do` lines in one program: one front, one park on every way out; each line through `do`; stops at the first line not done, on a life drop, death, a new menu or the budget, and lists the lines not run; at most 12 lines; a line may carry its own `--tell` |
| `look [--for UNIT]` | no | a picture; which readings that unit needs are unknown now |
| `tell NAME JSON` | no | the pilot states a reading (`readers.tell`); `--tell` on `do` does it just before the unit runs |
| `goal [show] \| set what= why= limit= measure= predict= means= ends= [checks=] \| add NAME [N] \| judge on\|behind "TEXT" \| end "WHY"` | no | the goal record (`goalrec.py`, `goal.json`, one line in status.txt). 22 Dec, rule 7: a key call (`do`, `seq`, `loop`, the old verbs) with no goal or an ended one (limit passed or measure reached) goes, with one `REMARK goal: ...` line and an event `remark` (23 Dec; before, it was refused); `set` takes any goal with what= and limit=, and keeps what does not fit as remarks, counted in the goal line. Checkpoints (default 30 %, 60 % of the WALL-clock limit) give one `goal pace` event each, said by the loop or the next call; the loop freezes when the goal ends while it runs. Counters are the goal's, across loops and pauses. `--safety "WHY"` gives one call's reason, logged. Stand-ins and replay only, NOT RUN LIVE |
| `found "why"` | no | after reflecting: clears the locked calls and the ALARM (`live_state.json`; the note is kept) |
| `board` / `next` | no | the scoreboard and the ALARM / the lowest unit that does not hold and whose parts all hold |
| `wait SECONDS [--until day\|alive]` | no | watch life and death; ends on day, on the respawn, or on the ALARM |
| `light`, `walk`, `dig`, `strike`, `roof` | YES | old verbs, thin aliases of `do` (torch, walk, dig1 or dig with --tiles, strike, place) |
| `preflight` / `selftest` | no | the checklist / stand-ins (also `units.py selftest`) |
`--film PATH --start S`: the same on a film, mode film, nothing pressed. Every call ends `safe to stop` or `NOT SAFE TO LEAVE: why`
and writes a trace line with the owner (`runs/YYYYMMDD.trace.jsonl`). Told readings go stale fast (enemy, ground 2 s,
blind 5 s): a program starts in seconds, so tell them with `--tell` on the `do` itself.

## The units (`units.py`; the bar comes from "names", never slot numbers: `item=WORD` picks the slot)
| unit | level | needs | made of | expect (what is seen) |
|---|---|---|---|---|
| key slot=N | 0 | lit | - | that slot is lit (closed loop on lit; digit->slot learned in `keymap.json`, else the wheel) |
| torch way=left/right | 2 | names | key | bright share round me rises and stays with the torch put away (day: the aimed tile changes) |
| dig1 way=W [seconds=1.5] | 2 | names, sight | key | the picture just ahead that way changed (a block broke or I sank) |
| place | 2 | names | key | the tile over my head changed (gap closed) |
| use item=W dx dy [seconds] | 2 | names | key | the picture at that point changed (weak: the item's own swing counts; 21 Dec: done 20 of 20 for 9 blocks) |
| block item=W dx dy | 2 | names | key | after the swing, the tile has the item's colour, twice .5 s apart (film: 12 of 12 day calls right; does not judge in the dark; not yet live) |
| chop dx dy / way=W [seconds=4] | 2 | names | key | the trunk column over the aimed place is gone (film: 7 of 7 holds right; cut-offs fitted to them; not yet live; prefer dx dy) |
| strike way=W [seconds wait] | 2 | names, enemy | key | nothing within 3 tiles that side, by `enemy` told AFTER the swing; else "needs a look" |
| walk way=east/west n=N | 3 | sight, ground | - | at least N-2 tiles gained, by the walker's own ledger |
| dig way=W n=N | 3 | names, sight | dig1 | N digs with an outcome |
| shelter [wait] | 3 | names, sight, position | torch, dig, place | 4+ tiles lower (position told before and after), closed over my head, lit |
| mount [way=W] | 2 | sight | - | within 1 s of the QuickMount key (from the bindings) the picture round my feet changes, and a .5 s push gains over 1.5 x a walk's 3.5 tiles (the land's slide). Stand-in only, not live |
| throw item=torch [where=down\|east\|west] | 2 | names | key | the torch selected, the Throw key (bindings): within 2 s the box below (or ahead) is 8+ brighter (raw). For a pit's floor BEFORE a drop. Stand-in only, not live |
| open dx dy [seconds=.2] | 2 | sight | - | a right click held at (dx, dy) from my middle: the reading "menu" (the bag) turns true and the area under the bag changes. Refused (no click) when the dark guard would refuse it, or the bag is already open. Stand-in only, not live |
`sight`: known by day; at night only when the look told `blind` false. Weak checks are named in each unit's `weak`.

## Rules the spine enforces
- A need unknown: refused, "needs a look". Look, tell, then call.
- No outcome: the same call is refused until `found "why"`. Owner of the fix = the lowest unit whose own prediction failed.
- A unit runs live only when its parts hold live (9 of 10 or better, at least 10 tries). Refusals are not attempts.
- Life lost (5+) or a death during a unit: the ALARM, the game frozen, every call refused until `found`.
- Any preflight FAIL, `not in front`, the mouse moved, life lost with nothing seen: no more key calls; look at the film first.

## How practice goes
Practice needs a safe place. While `board` shows nothing that can defend (strike) or shelter yet, the only safe place is
daylight with nothing near: establish it first (`wait --until day`, `look`), then the first `do`; stop on the ALARM.
1. `live.py next` names the unit. Practise it by day, in a safe place (dug in, nothing near), 10 tries.
2. Each try: `look --for UNIT`, look at the picture, `do UNIT ... --tell ...`. A miss: look at the picture and film,
   find the cause, `found "why"`, then try again. Never the same call blind.
3. The board counts; a unit holds at 9 of 10 live. Then `next` again. The board is the ladder; nothing holds by declaration.

## The running loop (`live.py loop`; `loop.py` + `holds.py`; body `bodies.LoopBody`)
One long process owns the fast layer at about 10 ticks a second; the pilot never waits on it.
- **Down** (no key from these calls): `live.py send set_orders player|JSON|@FILE`, `send set_stance NAME k=v`, `send drop_stance NAME`,
  `send set_task NAME k=v`, `send tell NAME JSON` (e.g. names), `send found "why"`, `send stop`. Lines go to `loop_inbox.jsonl`.
- **Up**: `live.py events [--since N]` prints the new events (`runs/YYYYMMDD.events.jsonl`): task set / done / no outcome / refused,
  stance broken, hit / low / dead with owner and picture, order applied, frozen, body refused (a key the dark guard or the bindings refused).
- **Orders are data** (`orders.json`): what the loop does by itself on hit | low | dead | stop. No order = freeze. The player's
  order after an unseen hit (`send set_orders player`): light_pulse + guard + `go way=away tiles=12`.
- **Stances**: `guard item=WORD [side=WAY]` (weapon in hand, use held, pointed at the side named or of the last hit);
  `light_pulse [every=3 lasts=.4]` (the auto-select key, read from the game's bindings, held for a moment: the torch comes out).
  **Tasks**: `go way=east|west|away tiles=N [until=READING]` (jumps when progress stops); `dig way=W [item=pick]` (smart cursor
  confirmed, pointer far, use held; done when the patch ahead changes).
  `explore way=east|west [tiles=60] [trail=13] [things=1]` (21 Dec night): ONE call for a long stretch of cave. Walks only while the lit
  floor ahead (`view.py`: sight.py + scene.py, read every .3 s, shifted by my slide) is longer than my stopping way; in the dark it
  holds Smart Select (the torch in hand, the dark guard then sees me lit) and taps use every `trail` tiles (a torch placed as a trail;
  never under water). Ends standing, the reason in its line, e.g. `explore east: +34 tiles, 3 torch tap(s), 21 s; ended: water ahead
  at 5 tiles (standing)`: done on tiles / water / a pit over 6 / a wall above my jump / ground that stays unlit with the torch out /
  something that stands out (new, not my torches) / blocked; no outcome on a hit, a fall into water (it swims back out first), no view.
  Sims (`explore_sim.py corridors 30 [rough] [dim]`, light numbers GUESSED): right reason 40 of 40 (plain), 39 of 40 (rough floor), 40
  of 40 (dim torches), 29 of 40 (both: the 11 others stopped on a drop whose floor stayed unlit, or blocked: safe, not the feature);
  never a step onto unlit ground (go + light_pulse: up to 34-47 in a row); about .63 torches per 10 tiles; 2.7-4.3 tiles a second of
  game. Plain `go` in the same corridors: 8 of 8 into the pool, 7-8 of 8 into the pit. A tick with a view read: worst 109 ms offline.
  NOT RUN LIVE. `ride way=W tiles=N` (after `mount`): the way held, no jump; ends on a hit, no gain for .8 s, the breath meter. NOT RUN LIVE.
  `heal` (the game's Quick Heal key, read as QuickHeal from the selected profile, refused when none is bound; tapped .1 s with priority
  over guard and light_pulse, which have the hand back the tick after; done when life rises 5+ within 1.5 s; a miss names the causes
  it cannot tell apart: nothing that heals in the bag, the healing cooldown, the key not taken). Stand-in only: NOT validated live.
- **Scene** (`scene.py`): light_pulse keeps the brightest picture of each look; when the look is judged it is read once into a short
  memory (ground height per lit column, things that stand out; unlit = unknown; gone after 4 s; shifted by my slide) and written as
  `runs/last_lit.jpg` (`live.py look` names it and its age). Reading "scene": known only when the reader holds (held out 20 Dec:
  ground 15/19, nearest thing 11/20: it does NOT hold, so go and guard behave as before). When known: go jumps a remembered 1-3 step
  before contact, ends on a wall above my jump or a pit deeper than 6; guard side=auto takes the nearest thing within 8 tiles.
- **Safety**: no start without preflight; the game not in front or the mouse moved = stop and freeze; any exit (stop, error,
  Ctrl+C) applies the stop order and ends with every key up. Escape is never pressed.
- **How a pilot uses it**: set orders first, then stances, then one task; read events; think ahead (next goal, what this task
  can serve later) while the task runs; on a miss look at the picture, `send found "why"`, then a new task.
- **Evidence so far**: stand-ins (`loop_test.py stand`) and my films (`loop_test.py film`, `table`). Nothing of it has run live.

## My locks (written 21 Dec night from the code; counts from the quiz hour 22:19-23:15; `preflight.py table` rebuilds it)
Every place where my own code refuses, freezes or stalls an act. Before a call: `preflight.py UNIT k=v ... [fact=v]` says go / REFUSED / FREEZE / NO OUTCOME / WARN, by which lock, and the one act that clears it (no input to the game; facts default to the state files and the newest picture). `preflight.py test`: tonight's refusals rebuilt as stand-in states, 21 of 21 predicted (one of them after a margin fitted on it, NEAR in preflight.py). `step.py` prints it before every task.

| lock | where | refuses | when | what clears it | why it exists | fired 12/21 22:19-23:15 |
|---|---|---|---|---|---|---|
| one-path | gamepad.entry_check (NotEntry) | every key-down, click, wheel or pointer move | the program is not core/live.py, limbs/menu_click.py or freeze.py | send it through core/live.py | 20 Dec: three live runs reached the keys by paths that skipped the gate (limbs/day.py, dig_down.py) | 0 |
| dark guard | gamepad.check (Dark), on every key-down/button-down | every key-down except the free ones (see below) | dark round me >= DARK_SHARE and light on me < LIT_SHARE (the newest grab, cached 0.4 s) | light on me (a torch placed or in hand, daylight); a hit opens 5 s (loop); `go dark=WHY` opens 5 s; menu_click `dark:WHY` | 20 Dec: three live runs walked, dug and fought at night with no torch (deaths 70-71) | 124 |
| never two loops | live.lock_take (loop.lock, beat 5 s, 30 s at start) | `live.py loop` | loop.lock has a fresh beat | `live.py send stop`, wait until loop.lock is gone | one owner of the keys at a time | 0 |
| ALARM | spine.Run.do / _watch | every `do` and `seq` call | life fell 5+ or I died during a `do` unit, or the death text shows | look, then `live.py found "why"` | 20 Dec: life went 100 to 26 during units and nothing noticed | 2 |
| missed before | spine.Run.do; in the loop a REMARK, the task goes (loop.remarks) | the same unit with ANY target | that unit gave no outcome and no found(why) since (kept in live_state.json across programs) | `live.py found "why"` (or `send found` into a running loop) | 21 Dec: a missed tunnel was called again with 5, then 8 tiles; no cause was ever written | 8 |
| needs a look | spine.Run.do (readers.need); in the loop a REMARK, it goes | a unit whose needs are unknown | names older than 120 s; at night sight needs `blind` told false within 5 s; enemy and ground 2 s | look, then tell (or --tell / send tell) in the SAME breath as the call | 20 Dec, the user: unknown is not clear | 2 |
| parts hold live | spine.Run.do (made_of); in the loop a REMARK, it goes (loop._gate) | a unit whose part has under 9 of 10 live (n >= 10) | scoreboard.json live score of the part | practise the part alone to 9 of 10; or `override` with a reason (loop) | 20 Dec: a guard whose part (select) stood at 7 of 10: deaths 73, 74 | 0 |
| smart cursor box | holds.Dig (Descend/Tunnel override themselves since 21 Dec) | `dig` with the smart cursor's box not seen | the box is not found round the aimed tile (it cannot be seen in a dark shaft) | light; or descend/tunnel (they dig to find out) | 20 Dec: 13 digs and tunnels refused in one day, 2 more in the night drill | 5 |
| freeze on an event | loop._apply: hit, hits (3 in 15 s), low, idle, slow, stance failed, senses lost, too slow, dead | everything after it in that loop | the event has no standing order (dead always freezes) | an order for it (`send set_orders`), or found(why) and a new task | 20 Dec: one blocking answer to a hit was 'freeze' | 2 |
| low_at | loop.tick (orders low_at) | the loop: frozen | life FALLS to low_at or under during a loop (since 22 Dec not when a loop starts under it) | found(why), heal, or a lower low_at | death 80: frozen at the third hit, life 56 | 1 |
| stall: no outcome | every task's own deadline (descend STALL 2.5 s, go: 3 jumps no gain, budget) | (ends the task) and then `missed before`: a remark in the loop, a refusal in `do` | nothing changed where the task looks, for its deadline | find the cause, found(why) | 19 Dec: 25 s swinging at nothing (check-when-no-outcome) | 16 |
| place: already lit | holds.Place.seen (units LIT .10) | (no outcome) a torch placed where it was already lit | bright share round me >= 10% before the torch | place a torch only where the look shows dark; found(why) | the torch is judged by the light it adds | 3 |
| stop line | live.Live.sense (Stop) | ends the verb | game not in front, mouse moved 60+ px, bag open, wall clock | raise the game; keep the mouse still | the player can always interrupt (CLAUDE.md) | 2 |
| seq limits | live.seq | the whole sequence before any key | more than 12 lines, or over --for-seconds | split it | 21 Dec: one front, one park | - |
| units' own refusals | units.py NotThere; strike; heal | that unit | the item is not on the bar by told names; nothing told within 3 tiles to strike; QuickHeal not bound | tell names / give item=WORD; look and tell enemy | never slot numbers (the bar is the player's) | 0 |
| menu in the dark | limbs/menu_click.py through gamepad.check | its keys (the bag key I) and clicks | the dark guard says dark | `menu_click.py dark:WHY ...` (logged 5 s) | the dark guard sits on win32api itself | 1 |
(dark-guard openings used in the window: 18 lines in dark_overrides.log)

The dark guard as gamepad.py reads at the end of 21 Dec night (changed tonight by another agent; my description from its docstring and code):
refuses a key-down or button-down when dark round me >= 50 % and light on me < 10 % (one grab per 0.4 s), EXCEPT: slot keys 1-0, the
wheel, M, Alt, pointer moves; the game's own Jump and SmartSelect keys (from its bindings: 0x20 and 0xA0 in the last loop's log);
a left click with a torch lit or with SmartSelect held (placing the torch it brought out). Still refused: walking keys, digging and
attack clicks, the smart-cursor key (Ctrl), the right click, the bag key. It never refuses under water (the breath meter, core/water.py).
It opens itself for 10 s when it has refused 3 acts within 6 s after a torch attempt that left me blind ("light cannot be made here").
`allow_dark(why, <=5 s)` stays the caller's hatch (`go dark=WHY`, a hit in the loop, `menu_click.py dark:WHY`). Not yet seen live.

What the counts say: 124 refusals by the dark guard in the hour (103 clicks, 13 jumps, 4 Ctrl, 3 east, 1 bag key); 8 `missed before`
refusals, 5 of them in 9 s at 23:05 (I called place and descend again without a found); 2 `needs a look` (blind told 6 s before the
call, fresh 5 s); 16 tasks ended with no outcome. Of 7 descend no-outcomes, 3 were the dark guard at the start (34, 33, 34 keys refused)
and 4 stalled midway (8-21 tiles under the last light) with NO refusal logged; 3 other descends went on into the same darkness and
finished, so "leaving the light" does not split them: cause not known (next: a film look at a stall).
Still standing in the state files now: live_state.json has `go` missed (23:12:34, the water exit): the first `go` of the next run
is refused until `live.py found "why"`.

## A step, my lessons, taking a task in (21 Dec night; offline only, none of it run live)
- `step.py TASK... [--budget S] [--first FILE] [--dry]`: one loop with the tasks, stop, the events that matter, one parked look,
  runs/step_last.jpg and step_last_br.jpg; prints preflight and rules first (a forecast: the step is sent whatever it says).
  `step.py cost`: where the clock went. Quiz hour, 32 loops: loop start -> first task 2.4 s, tasks 5.8 s (median), outcome -> loop
  ended 2.4 s, -> the look's picture 2.1 s, the look -> next loop started 24.3 s (my reading + the next start-up); a cycle 41 s median,
  game time 22 % of the clock. Mechanical part about 7 s a cycle; the rest is me and start-up (not split by the logs).
- `rules.py before ACTION [facts]`: at most 5 questions from my memory files for that act (descend, go, place, stop, name, hide...).
- `goals.py takein "TASK" MIN`: measure per minute, means, what is not a means, what to look at first, the stop (clock or player).
  `goals.py cases`: the same value() on general means in the quiz's four situations and with one fact changed (10 of 10 as I expected).
- `scenario.py compare night [N]`: case (i) in L3 (hide in the pit / dig where I stand / walk on guarded). SIMULATOR ONLY.

## Surface travel

Send `set_task travel way=east tiles=80 item=dirt` to the loop. Use east or west and 1 to 1000 tiles. Omit item to prevent construction.
Travel measures net horizontal displacement from the starting point using the existing screen motion estimate. It cannot identify an ocean.
It walks in segments of up to 40 tiles. A confirmed stop before water, a pit or a high wall can start the bridge skill.
The skill uses the named material for a level bridge or stairs. Travel resumes after construction.
A failed skill or a repeated build without one tile of net gain ends the task with no outcome.
Watch the travel stage events for the active skill. The existing standing orders still handle injuries.
Offline checks from this directory use `python travel_route_test.py` and `python travel_test.py`.

## Offline verification on Windows

Run `python verify_sim.py` from this directory. The runner pins itself and its children to one logical CPU and runs one check at a time.
It returns a nonzero exit code for failures or reported skips. The ocean checks reproduce six incidents. They do not test reaching the ocean.
The route checks exercise the travel task. The crystal checks use the existing heart plan on saved terrain.
They require the local terrain_heart_windows.npz file. All cases must pass for a green result.
The separate Eye model uses dodge, 200 life, 10 defence, a gold bow, flaming arrows, five potions and full contact damage.
Seeds 0 through 99 must give at least 90 wins and 60% mean arrow accuracy. This model does not exercise live screen recognition or input.

## Life Crystal search

The character starts on the surface. The search ends when a Life Crystal enters the inventory.
The optional `descend tiles=60 cave=1` task can end early after 12 tiles of descent if the body sees five lit floor columns to either side.
The body reports the direction in a `passage` event. The pilot can then send `explore` toward that opening.

The offline pilot in `rehearse_pilot.py` listens for that event and for a crystal in the current view.
It remembers the sighting by position when the torch moves. It drops the target after death, collection or eight attempts.
The live pilot still needs a source of crystal sightings. The simulator supplies them from lit tiles.

- `python cave_search_test.py` checks two constructed passages. Both start in darkness below a flat surface. The player starts above ground.
- `python verify_sim.py crystal` checks three nearby pickups and six surface searches on saved terrain. Each search has 30 simulated minutes including planning time.
- The nearby checks include using the crystal to increase maximum health. The surface checks require collection only.
- The terrain samples have no underground enemies. A simulated success cannot establish live survival.
