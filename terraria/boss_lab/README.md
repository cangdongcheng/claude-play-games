# Practice fights against the Eye of Cthulhu (17 December 2026)

`sim.py` is the fight in plain Python: the Eye in Classic mode and my own body, in the true numbers of the game. The fighter gets only
what `player.py` gets: 12 looks a second, 0.15 s old, 8 pixels of noise, 4 % of the looks begin a gap of 2 to 5 looks.
`rules.py` holds the contestants, `search.py` tried 54 sets of numbers, `arena.py rules | worse | prepare | prepare25 | eyes` makes the tables,
`check.py` asks the new `dodge()` of `player.py` eight questions. Nothing here touches keys, mouse or screen.

Fight: 180 life, defence 4, gold bow with flaming arrows, line of 86 tiles, Lesser Healing Potions.

| Won | my numbers | unsure ones 12 % worse | 25 % worse |
| --- | --- | --- | --- |
| today's `boss` order | 42 % (200 fights) | 0 % (60) | 0 % (40) |
| **new rule, now in `player.py`** | **99 %** (200) | 53 % (60) | 0 % (60) |
| new rule, 6 looks a second | 90 % (60) | 8 % (36) | not run |

A won fight takes about 2 minutes and one or two potions; 60 s of potion sickness allows no more. Dawn is no danger.

Preparation, new rule, 12 % worse, 60 fights each (chance alone moves a value by about 6 points):

| nothing | +1 heart | +2 | +3 | 250 life | defence 10 | line 120 tiles | line 170 | defence 10 and +3 hearts |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 53 % | 63 % | 77 % | 88 % | 88 % | 87 % | 62 % | 75 % | 97 % (36 fights) |

With everything 25 % worse even 250 life wins nothing; defence 14 and 250 life win 28 %.
A second line 7 tiles higher was not simulated: a jump reaches only 6.6 tiles, so this rule could not use it.

## The rule
1. Never stand still: run along the whole line, away from the Eye, turn 10 tiles before the end. Jump only when the jump avoids a bite.
2. Shoot servants first when they come near (one arrow each): they bit 8 times a fight, now once.
3. Drink at 70 % life, not at 48 %.

Tried and not better: only running (36 %), running and jumping (58 %; both 45 fights), crossing the line once per round of charges, dropping through the
platform (the way back up needs the hook), and a planner that plays the Eye's habits 2.4 s ahead (too slow and no better; not kept).

## What is sure and what is not
Sure (wiki): life, armour and bites of the Eye, life and bite of the servants, bow, arrow, burning. Sure (`player.py`): my own movement.
From memory, not checked: its speeds, pushes and pauses, its box of 100 x 110, the immunity of 40 steps, healing by itself and at the campfire.
Guessed: noise and gaps of my eyes. **Not in the simulation:** other monsters of the night, loot hearts, the Eye breaking into two blobs or being
lost against the dark sky in my eyes, pushing over the end onto uneven ground. So 99 % is the value for a kind world, not a promise.
