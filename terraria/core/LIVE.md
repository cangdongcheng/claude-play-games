# First live check of the new core (core/live.py)

Daytime, Claude 4 in the test world "Claude Test 1", standing on flat surface ground, sword in hand (select it yourself first).
Two minutes. One verb per call. Commands from `C:\Users\CANG_DONGCHENG\project\claude-play-games\terraria\core`, python = `..\..\.venv\Scripts\python.exe -X utf8`.

## The commands, in this order

| # | command | keys? | what it proves |
|---|---------|-------|----------------|
| 0 | `live.py selftest` | none, no game | the guards on a stand-in game. Must end `ALL OK`. |
| 1 | `live.py preflight --front --park` | none | window, size, bar, sword lit, hearts, ground reader. Must end `ALL PASS`. |
| 2 | `live.py look --front --park` | none | one sense in words: life, in hand, things seen, tiles, what `ahead()` says east and west |
| 3 | `live.py walk east --seconds 10 --dry --front --park` | none (live senses, keys on paper) | the whole loop on the live picture; the `presses` line shows what WOULD have been pressed |
| 4 | `live.py walk east --seconds 15 --front --park` | **YES** | the first real verb; the recorder films it |
| 5 | `live.py look --front --park` | none | where it ended |
| 6 | `live.py walk west --seconds 15 --front --park` | **YES** | back the other way (only if 4 passed the stop rules below) |

`--front` raises the game (one Alt tap, the way gamepad.front does); every guard needs the game in front, or the call ends `not in front`.
`--park` puts the desktop in front afterwards so the world stands still while you think (CLAUDE.md: never think while it runs).
Max life defaults to 100 (Claude 4). Another character: `--life N`.
`cross east|west` only after a walk ended `sheer drop`, and only after `look` shows the pit.

## Reading the output

Before acting it prints `purpose / measure / success / stop / keys`. `keys: SENT TO THE GAME` is the only line that means real keys.
After:
- `ledger:` the row: `got` is how it ended. A walk with no goal ends `over budget` when it did its seconds: that is the success.
- `measure:` tiles gained the way meant. A daytime surface walk should give 5-10 tiles/s.
- `keys:` changes and presses. More than about 2 jumps per 10 tiles of flat ground = unnecessary actions.
- `life:` lost, and `hearts hidden on N looks`. N > 0 on open ground means the heart reader is failing, not a menu.
- `looks:` rate (live should be 12-17/s), `longest gap` (over 0.45 s = the keeper let go; `re-sends` counts how often keys were sent again), ground readings (about 2/s live).
- `ahead():` how often each answer came. Mostly `walk`, a few `hop`. Many `slow` = the reader sees too little ahead. `sheer drop` on flat ground = a misread.
- `tape:` / `film:` where the record is. Look at the film around any surprise before the next call.
- `LAST:` must say `standing; keys down: none`. If not: stop, look at the screen.

## Stop rules (for the pilot)

- Any preflight FAIL: fix that thing (sword in hand, game in front, 1920 x 1080) or stop. Never work around a FAIL.
- `got` is `blind`, `no weapon`, `not in front`, `mouse moved`, `wall clock`, or the measure is under 1 tile/s: no more key calls. Look at the film first.
- Life lost on a daytime surface walk with no enemy seen, or `life low`: stop the test.
- Night (the `dark: True` in `look`) or an enemy group on screen: not this check. Come back by day.
- The verb ends by itself: within its seconds, 10 more by the wall clock at most. Ctrl+C also ends it with all keys up.
- The user moving the mouse or switching windows ends the verb with keys up. Do not restart until they say so.
- Never anything that presses Escape. Nothing in live.py can.

## Tested offline only (20 Dec night)
`selftest` (guards) and `walk` on 9 film minutes, keys on paper (`--film PATH --start S --again` runs the verb again after each end):
no crash, 14-15 looks/s of film time, longest look gap 0.25-0.4 s (one 1.7 s on a loaded machine), a new ground reading every ~5 looks,
LAST always `keys down: none`. Ends were mostly `sheer drop` and `blocked` (the player's own moves, not mine). Seen in the State:
x jumps of 2-3 tiles that come back within a look or two (4-32 a minute: Feel, not this adapter), life flicker on the squeezed player_08
film, 4-15 % of things seen right over my head (maybe pickup text). Max life read from the hearts is wrong (180-960 for 5 hearts): use `--life`.
Not yet seen live: the keeper re-send, `not in front` / `mouse moved` / `bag open` through game.Game(leave=True), the sword role on
Claude 4's bar (only `Wooden Sword#lit` is in the icon library), the recorder start, Claude 4's hearts against `full.txt` (680 = 5 full hearts).

## Light: telling the system what I own (20 Dec, `means.py`)
The walker no longer hardcodes the torch: it asks `means.py` how to see the ground ahead, from what I own. Hands-free light first
(helmet, Shine Potion, light pet: the sword stays in hand), then the torch in hand. What is read: the bar (`limbs/hotbar.py`);
the torch is assumed on it. Armour, accessories, pets and buffs are read by nothing yet, so the pilot says what is ON:
    live.py walk east --cave --own "Mining Helmet"            worn: no torch in hand at night
    live.py walk east --own "Shine Potion"                     drunk by the pilot just before (10 min, wiki)
An item not in the table: `--own "Fairy Bell:worn"` (kinds worn / hand / placed / far). Covered by `live.py selftest` (--own line).
Untested live. Far lights (Flare Gun, Glowstick) are used only in the practice world (`agent.light_far`); live, shoot one yourself.

## Night scripts go through live.py (20 Dec, after deaths 70-71)
`limbs/day.py hide / fight / chop` are started ONLY by `live.py hide SECONDS`, `live.py fight SECONDS`, `live.py chop SECONDS a|d`
(add `--front --park`). Each: preflight -> fear from the first looks (`core/fear.py`) -> while fear is over what the verb tolerates
(hide .45, chop .55, fight .85), information acts first (light through means.py: torch in hand or placed; look) -> the recorder
checked -> day.py as a child -> its expectation judged on the senses (hide: 4+ tiles lower and roofed; chop: no STUCK; fight: life
read, nothing within 6 tiles). A failed one prints `NO OUTCOME: find out why` and the same verb is refused until
`--found "what I found"`. Every call ends with `safe to stop` or `NOT SAFE TO LEAVE` and what would make it safe.
Tested on a stand-in game only (`live.py selftest`); never run live yet.
