# The one live path: `terraria/core/live.py`

Two layers, one narrow interface. Fast code: units on the spine (`spine.py`, `units.py`), readings by name (`readers.py`).
The pilot (a model that looks): picks the unit, looks, tells readings, reflects on misses. Only `live.py` sends keys
(`gamepad.py` refuses any other program; `menu_click.py`, `freeze.py` excepted). Escape is never pressed.
Commands from `terraria\core`, python = `..\..\.venv\Scripts\python.exe -X utf8`. Add `--front --park` to live calls.

## The interface (one call = one program = one unit)
| call | keys? | what |
|---|---|---|
| `do UNIT key=value ... [--tell NAME JSON]` | YES | one unit through `spine.Run` (live): expected, seen, result, owner of the fix, picture, board line |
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
