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
