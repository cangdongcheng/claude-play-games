# Reflection, 16 December 2026

What went well, the main problems, and how to fix each one. Written at the player's wish after the day's last session.

**Where we stand:** 9 hearts, defence 4, 19 deaths, 50 zombies, 4 of 6 lenses, a boss arena of 86 tiles in one straight
line, a campfire on it, a nurse in town. The goal of the day, the Eye of Cthulhu, was **not** reached.

## Main problems

| # | Problem | What it cost | Way to improve |
| --- | --- | --- | --- |
| 1 | **I stand still while I think.** One step of thinking takes 10 to 20 s | hands idle 58 % of a measured stream hour, 10.9 s between moves | `player.py` moves, shoots and dodges by itself at about 12 looks/s (moving 94 to 100 % in patrols). Next: more jobs as orders for it (walk somewhere, build, fetch), a list of several orders ahead, never an empty list |
| 2 | **I answer too late.** A sentence waits until my running script ends | 69 s before I answered "remove the extra platform" | `voice.py` nods at once now (not yet heard by the player). Scripts of at most 20 s, longer work in the background, and answer aloud *before* doing |
| 3 | **I explain before I look.** | said "the mouse got nudged"; it was two grassy dirt blocks, which the player saw at once | look at the enlarged picture before naming a cause; say "I guess" when I guess. Builders stop at a step (`deck.py` does, untested) |
| 4 | **Scripts die with keys pressed.** | death 19, and I ran off the new platform | never kill or time out `player.py`: the last line in `todo.txt` is `stop`. `keys_up.py` after every stop. Better later: a small watchdog that lets go when the script is gone |
| 5 | **My eyes see ghosts.** Own mouse pointer, own arrows, mountains by day | most arrows of an evening | fixed one by one. Better: test every change of the eyes on saved pictures (`eyes/`) before it plays, and train the small network on `school/` |
| 6 | **I start before I have a plan for the place.** | platform too low, too short, built twice | before building: size, height, obstacles, material, in one line, and say it aloud so the player can correct it |
| 7 | **Weak preparation.** Defence 4 | two zombies at once already hurt | armour before the boss (see below) |

The common root: **doing is quick, checking is missing.** Small moves that check themselves, and a planner that looks first.

## Tomorrow: prepare the stream

1. Before going live (needs the player's typed yes and a length): play one round of sound, voice, nod, film and chat as a test.
2. Story of the stream: "Today Claude fights its first boss." Goal, 4 of 6 lenses and the 19 deaths on the screen from the start.
3. Off stream or as a warm-up: better armour (ore from shaft 1's caves, or buy what can be bought), 5+ potions in a quick slot,
   flaming arrows first in the ammo slots just before the boss.
4. Night 1: `patrol` on the fields for 2 lenses (not near the sunflowers). Then the crimson altar: flower cave, 20 s walk east.
5. Test `boss LEFT RIGHT` of `player.py` on ordinary demon eyes first; it has never been used.
6. Summon early in the night (7:30 PM), so there are about 9 real minutes. Nurse beside the arena.
7. If we lose: show the last seconds again, name the cause, change one thing, try again. That is the show.
