# The one live path (since the subtraction of 20 Dec 2026)

Only `terraria/core/live.py` sends keys to the game. `gamepad.py` refuses a key-down, click, wheel or pointer move from any other
program (`limbs/menu_click.py` for menus and `freeze.py` excepted) with an error naming `core/live.py`. Everything else that could
press keys is in `terraria/retired/` (its README lists each file). `limbs/day.py` and `limbs/atlas.py` are retired in place: do not run.

One loop per call: **look, decide (me), act (one verb), check (the verb's outcome)**. What next is the pilot's choice.
Commands from `terraria\core`, python = `..\..\.venv\Scripts\python.exe -X utf8`. Add `--front --park` to every live call.

## The verbs
| verb | keys? | what it does |
|------|-------|--------------|
| `selftest` | none | stand-ins: guards, small verbs, the one-path guard. Must end `ALL OK`. |
| `preflight` | none | window, size, bar, sword lit, hearts, ground reader. Must end `ALL PASS`. |
| `look` | none | life, in hand, dark, things seen, tiles, what `ahead()` says east and west |
| `light [east\|west]` | YES | torch in hand, one placed beside me; lit only if the dark guard's reading says so |
| `walk east\|west [--seconds N]` | YES | the walker (agent.walk), recorder on; `--dry` / `--film` keep keys on paper |
| `dig left\|right\|down\|up [--seconds N]` | YES | pick in hand, then `gamepad.dig_toward` (smart cursor, pointer far) |
| `strike left\|right [--seconds N]` | YES | sword in hand, swung that way for N s; fewer things on that side = success |
| `roof` | YES | three blocks (platform role) over my head; roof read by the ground reader = success |

Every verb prints `purpose / measure / success / stop` before, the outcome after, `NO OUTCOME` when its expectation failed, and ends
with `safe to stop` or `NOT SAFE TO LEAVE: why`. After NO OUTCOME: look at the film and find out why. Never run the same verb again blind.

## Stop rules
- Any preflight FAIL: fix it or stop. Never work around a FAIL.
- NO OUTCOME, `not in front`, `mouse moved`, life lost with no enemy seen: no more key calls; look at the film first.
- The user moving the mouse or switching windows ends the verb with keys up. Wait for them.
- Never anything that presses Escape. Nothing in live.py can.

## The ladder
A rung counts only after it works several times in a row in the game, on film. Nothing new is added before the rung below holds.

| # | rung | verbs | proven live |
|---|------|-------|-------------|
| 1 | stand, light, look at night | `preflight`, `light`, `look` | never |
| 2 | walk 20 tiles by day | `walk` | never |
| 3 | kill one slime by day | `look`, `strike` | never |
| 4 | dig in by day: dig down 6, roof | `dig down`, `roof` | never |
| 5 | dig in at night | `light`, `dig down`, `roof` | never |
| 6 | chop a tree | (dig toward the trunk with the axe: not built) | never |

Proof column: date, film name, and how many runs in a row.
