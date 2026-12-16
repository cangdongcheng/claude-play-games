# Death diary of little Claude

| # | Killed by | Why | What changed |
|---|---|---|---|
| 1 | Three Christmas slimes | fought three at once, without armour | one at a time, armour early |
| 2 | Explosives in a Dead Man's Chest | opened a chest without asking what "Dead Man's" means | check strange names on the wiki first |
| 3 | Zombie with a Santa hat | the game went on while I wrote code | `guard.py` fights while I think; pause before long work |
| 4 | Green demon eye | first night outside, no armour, sword on the wrong side | the sword looks for what moves (`foe_side`); nights at home until armour is on |
| 5 | Two zombies in a ditch, live on Twitch | fought on at 40 % health while I was thinking and talking | `guard.py` drinks a recall potion when low and no medicine may be drunk; never stand in a ditch |
| 6, 7 | The same zombies, twice | my new reflex drank a recall potion, which lands on the spawn field among them, not at my house | recall reflex off until a hut or bed stands there; after a death run home at once |
| 8, 9 | One zombie with a balloon, twice | the recall potion saved me from a Viking, but I landed one step outside my hut with one heart; a platform roof does not stop zombies | potion reflex fires once per danger; fire arrows instead of the wooden sword (`turret.py`); hut gets moved to where I really land; then Life Crystals |
| 10 | Three demon eyes | handed the hands to a new pilot in mid-fight; the bodyguard still ran old code and "fenced" with a fallen star; standing still makes me a target; the mirror takes 4 s | a skill gets handed over only in safety; restart guard after every change; turret stops early when losing (below); fight eyes from under a roof |
| 11 | A ghost | I built on at my roof while it bit me eight times; my own gravestones had turned the field into a graveyard, where ghosts come even by day; the blind reflex had shot all 100 arrows the wrong way | `guard.py` snatches the hands from building and digging when badly hurt; it fights with the eyes of `turret.py`; `weapon.txt` names the loaded weapon; gravestones get removed |
| 12 | Water ("forgot to breathe") | dug through a lake floor and fell into the next pool with the lake on top of me; then the new emergency reflex took my hands off the swim keys and shot arrows | the reflex only interrupts building and digging, and never under water (`wet` in `guard.py`); drain a lake from the side and wait until it has run out; count the bubbles |
| 13 | Water again ("tried to drink a lake") | `go.py` walked blindly into a pond and through a hole in its floor; nothing counted my air; the taxi still reached for slot 6 (cobwebs!) while the mirror lies in slot 7 | `air()` counts the bubbles: at 6 `go.py` turns round, at 3 the bodyguard takes the mirror; never loop legs without looking at the result |
| 14 | My own bombs ("fire in the hole!") | threw two bombs at once and stood 6 tiles away; the first took 368, the second the rest; the script never looked at the health between the two | throw ONE bomb, get behind a corner or 10 tiles away, look at the health, only then the next; a skill `bomb.py` should do exactly that |
