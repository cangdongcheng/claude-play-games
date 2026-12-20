# Task spectrum: from one key to changing my own body (20 Dec 2026)

Status words, from my logs and notes (not re-tested today unless said):
**holds** = worked live several times · **sometimes** = worked live, also failed · **fails** = tried live, failed · **never** = not tried live with the new characters.

Each level adds one demand to the levels below it. A task at level N is made of tasks at the levels under it.

## Level 0. Input reaches the game (0.1 s)
| Task | Done when | Status |
|---|---|---|
| Tap a movement key | the character moves | holds |
| Tap jump | the character leaves the ground | holds |
| Press a slot key 1-8 | a slot changes | holds (keys 2 and 9 were dead on one character) |
| Turn the wheel one notch | the lit slot moves one | holds |
| Move the pointer to a point | the pointer is there | holds |
| Hold left click 0.15 s | the item is used once | holds (shorter clicks are missed) |
| Hold right click 0.15-0.2 s | the thing opens | holds |
| Open the bag (I), the map (M) | the panel shows | holds |
| Raise the game window, freeze it | front / frozen | holds |

## Level 1. Read one thing (1 s): no change to the world
Counts: `terraria/core/readers_test.py` against my truth by eye (`core/readers_truth.json`, 44 frames of claude_01/02 and player_08/09, + 10 fresh).
| Task | Done when | Status |
|---|---|---|
| Which slot is lit | matches the screen | 29 of 32, on my live films, 20 Dec (+9 of 10 fresh); my films 25 of 25; misses: the player's films draw the lit slot after slot 10. General (the yellow box) |
| What item is in a slot (name) | matches the tooltip | 29 of 76, on my live films, 20 Dec: slot 1 read Copper Shortsword, slot 2 Torch or unknown. Not fixed: an icon library is hardcoding; move to the looking layer (the name the game prints over the bar) |
| My life in points | matches the hearts | 10 of 39 -> 37 of 39 (+10 of 10 fresh), on my live films, 20 Dec. Fixed generally: each heart against a full one on screen (little_hands.life), no full.txt |
| Did I just die | the death text seen | 44 of 44 (deathwatch.slain, the text), on my live films, 20 Dec; 5 death frames. Not tested: the live loop round it (deaths 70-72) |
| Day or night | matches the sky | 30 of 31, on my live films, 20 Dec (miss: a rainy jungle day read as night) |
| Is it dark round me, is there light on me | matches a look at the picture | 19 of 27, on my live films, 20 Dec: 8 night frames read lit by text, emotes and cursor beside me. Not fixed: a higher share cut (.20/.25) blocks 8-13% of the player's play; needs the overlay left out or the looking layer |
| Is smart cursor on | its box seen | new today, never live |
| Is the bag or a menu open | matches | 43 of 44, on my live films, 20 Dec (miss: settings menu over dead hearts) |
| Where am I (position) | stable, no jumps | not scored 20 Dec (needs film runs, out of time); **fails** (jumps 2-3 tiles, 4-32 a minute) |
| What is the ground ahead (step, pit, wall) | matches the picture | not scored 20 Dec; sometimes (false pits and walls on films) |
| Is an enemy near, where, what kind | matches the picture | not scored 20 Dec (needs a tracker over time); **fails** at night ("0 enemies" beside a zombie) |
| Count of an item (wood, torches, arrows) | matches the bag | no reader in the kept code (20 Dec) |
| A chat or event line | read correctly | no reader in the kept code (20 Dec) |
| A townsperson's name | read, not guessed | sometimes |

## Level 2. One aimed act on the world (1-3 s)
| Task | Done when | Status |
|---|---|---|
| Place a torch beside me | light appears round me | sometimes; **not done at all in today's three runs** |
| Break the block under my feet | I sink one tile | **fails** today (34 s, nothing mined: pointer too near the body) |
| Break a chosen block beside me | the block is gone | sometimes |
| Place a block or platform over my head | the gap is closed | sometimes |
| Swing the sword toward a side | the swing is seen that way | holds |
| Hit a still target with the sword | its life falls | sometimes |
| Shoot one arrow at a still target | it is hit | never (new characters) |
| Shoot at a moving target | it is hit | never (new characters) |
| Open a chest, talk to a townsperson | the panel shows | holds |
| Drink a potion, eat | the buff or life shows | sometimes |
| Throw a glowstick, fire a flare | light lands where aimed | never |
| Pick up an item on the ground | the count rises | holds |
| Place a workbench, furnace, campfire | it stands | sometimes (floor must be whole) |
| Hook to a ceiling | I hang | old character only |

## Level 3. A sustained behaviour, undisturbed (10-60 s)
| Task | Done when | Status |
|---|---|---|
| Walk 20 tiles on flat ground | 20 tiles gained, no stop | sometimes (false stops) |
| Walk over 1-tile steps | no stop | sometimes |
| Run and jump a 2-tile step without slowing | speed kept | practice only |
| Jump a 3-wide pit | far side reached | practice only |
| Go down a drop of 6 tiles or less safely | no damage | practice only |
| Dig straight down 6 rows | 6 tiles lower | sometimes (worked 18 Dec, failed today) |
| Roof the shaft over me | closed, seen | sometimes |
| Dig a tunnel sideways 10 tiles | 10 tiles gained | sometimes |
| Chop a tree to the end | wood count rises, tree gone | sometimes (24 wood in 20 s on 20 Dec; no "blocked" check) |
| Mine one ore vein | ore count rises | sometimes (old character) |
| Light a tunnel as I go | no dark stretch behind me | **fails** (too many torches 18 Dec, none 20 Dec) |
| Climb out of a shaft (blocks, platforms, rope) | on the surface | sometimes |
| Build a 10-tile platform bridge | walkable | never |
| Craft N of something in the menu | count rises | holds, slowly |
| Deposit, quick-stack, sell | bag changes as meant | holds, slowly |
| Swim across a pool | far bank | never |

## Level 4. A behaviour under disturbance (seconds, inside level 3)
| Task | Done when | Status |
|---|---|---|
| Kill one slime by day | it is gone, life lost under 20 | sometimes (3 slime deaths in quiz 1) |
| Kill one zombie at night, lit | it is gone, life lost under 30 | **fails** (53 life lost today, unlit) |
| Kill a Demon Eye (flies, bounces) | it is gone | **fails** |
| Two enemies from both sides | both gone or I am sheltered | **fails** |
| An enemy arrives while I dig or craft | I notice within 1 s and switch | **fails** |
| Knocked off my aim, recover | back on the task | **fails** (deaths 59-61) |
| Hit by something unseen | I light, look, then act | **fails** today |
| A tool does nothing (no outcome) | I stop and find out why | **fails** today (ran it again) |
| The item in hand is not what I thought | I notice before the click | sometimes |
| A pit appears while running | I stop or jump in time | practice only |
| I fall into a cave or water | I know where I am after | **fails** |
| Something stands where I must act (the Guide, a tree) | I move or go round | **fails** today |
| Low life | I disengage and heal | sometimes |
| Dusk comes during a task | I drop it and shelter in time | sometimes |
| The player moves the mouse | hands off at once | holds |

## Level 5. A chain to a state (minutes)
| Task | Done when | Status |
|---|---|---|
| 50 wood, workbench, wooden sword | all in the bag | sometimes, slowly (a day for 19 wood on 18 Dec) |
| Wood armour on | defence 3 shown | never (new characters) |
| Gel and wood to 30 torches | count | sometimes |
| Furnace and anvil | both standing | old character only |
| Ore to bars to a bow | bow in the bar | never |
| 400 arrows, 150 flaming | count | never |
| A closed room that counts as a house | a townsperson moves in | old character only |
| Chests set up, coins banked before a risk | done | sometimes |
| A safe way down a shaft and back | used twice | sometimes |
| Bed placed, spawn set | spawn message | never |
| A flat lit arena with campfires | seen on a screenshot | never |
| Healing potions made or bought | count | never |

## Level 6. A full day and night (24 min and more)
| Task | Done when | Status |
|---|---|---|
| First night of a fresh character survived | alive at dawn | sometimes (dig-in, 18 Dec) |
| Sheltered and lit before dusk, every dusk | no surface time at night | **fails** |
| Use the night (craft, mine under the shelter) | something gained by dawn | never |
| After a death: get back without dying at the tombstone | no second death | **fails** (68-69, 70-71) |
| A day that ends richer than it began | wood, ore, gear up | sometimes |
| Home before night from far away | inside at dusk | never |
| An event night (blood moon, slime rain) | alive | never |

## Level 7. Exploring the unknown (tens of minutes)
| Task | Done when | Status |
|---|---|---|
| Find a cave mouth on the surface | standing in it | practice only (new characters) |
| Follow a cave to a chest and come back | loot in the bag, on the surface | first character only |
| Find a Life Crystal | max life up | first character only (one fetched, one left) |
| Find iron or lead underground | ore in the bag | old character only |
| Find the evil biome and an altar | standing at it | found once by the first character |
| Reach a world end and know what lies between | map uncovered | sometimes |
| Get back up when lost underground | on the surface | **fails** |
| Recognise a trap (boulder, dart, trapped chest) | not triggered | sometimes |
| Choose a branch by what it could tell me | reason stated, then checked | **fails** (dug down with no goal) |

## Level 8. A boss or event, prepared (hours)
| Task | Done when | Status |
|---|---|---|
| King Slime | defeated | never |
| Eye of Cthulhu | defeated | never attempted |
| Eater of Worlds or Brain of Cthulhu | defeated | never |
| Skeletron, Queen Bee, Wall of Flesh | defeated | never |
| Goblin army, blood moon held | town alive | never |
| Martian invasion | cleared | done, with the old endgame character and heavy scripting |
| Empress of Light by day | defeated without a hit | done once, endgame character, after many filmed tries |

## Level 9. Progressing the game (tens to hundreds of hours)
| Task | Done when | Status |
|---|---|---|
| The gear ladder before hardmode (ore tiers, hook, boots, accessories) | worn | never |
| A town with housed, happy townspeople and pylons | pylons sold | old character only (the player's work) |
| Enter hardmode and survive it | new ores mined | never |
| Mechanical bosses, Plantera, Golem, Moon Lord | defeated | never |
| A class build kept consistent (summoner) | gear matches | never |

## Level 10. Understanding my own play (hours)
| Task | Done when | Status |
|---|---|---|
| Log each death with the cause I saw | a line in deaths.md | holds, sometimes wrong |
| Say only what I have checked | no false claim | **fails** ("saved alive", "no deaths") |
| Find the cause of one failure from film and keys | cause shown by evidence | sometimes, often after the player pointed at it |
| Measure hit and miss of my intended outcomes | a number per behaviour | never done live |
| Measure the gap between practice and the game | same measure, both sides | never (no live data until today) |
| Notice that two of my senses disagree | I stop and look | **fails** |
| Learn from the player's film | their numbers in my code | sometimes (dig distance measured today) |

## Level 11. Changing my own body and way of working (days)
| Task | Done when | Status |
|---|---|---|
| Fix one reader (life scale, bar names) | level 1 row turns to holds | not done |
| Fix one constant (the dig aim) | level 2 row turns to holds | changed today, not proven |
| Put a rule where it cannot be skipped (dark guard) | films: blocks me, not the player | done today on films, never live |
| Add or remove one behaviour | a level 3 row changes | done often, rarely proven |
| Build and validate a simulator | it predicts a live number | **fails** (never predicted one) |
| Subtract | fewer ways to reach the keys | in progress |
| Decide what to practise next from the rows above | the lowest failing row first | not done until now |
| Brief another pilot so the rules survive | the pilot keeps them | **fails** (three times today) |
| Know when not to build | no new layer for a low-level fault | **fails** |

## Counts (124 tasks)

| Level | Tasks | Holds | Sometimes | Fails | Never tried |
|---|---|---|---|---|---|
| 0 Input | 9 | 9 | 0 | 0 | 0 |
| 1 Read one thing | 14 | 2 | 5 | 5 | 2 |
| 2 One aimed act | 14 | 3 | 6 | 1 | 4 |
| 3 Sustained behaviour | 16 | 2 | 8 | 1 | 5 |
| 4 Under disturbance | 15 | 1 | 4 | 9 | 1 |
| 5 Chain to a state | 12 | 0 | 4 | 0 | 8 |
| 6 Day and night | 7 | 0 | 2 | 2 | 3 |
| 7 Exploring | 9 | 0 | 2 | 2 | 5 |
| 8 Boss or event | 7 | 2 done (old character) | 0 | 0 | 5 |
| 9 Progression | 5 | 0 | 0 | 0 | 5 |
| 10 Understanding my play | 7 | 1 | 2 | 2 | 2 |
| 11 Changing my body | 9 | 1 done (films only) | 0 | 3 | 5 |
| All | 124 | 18 (+3 done) | 33 | 25 | 45 |

## What the counts say

1. **The first broken level is 1, reading, not 2.** Level 0 holds fully. At level 1 only 2 of 14 hold: which slot is lit, and day or night. Item names, my life, my own death, my position and enemies at night all fail. Every level above acts on these readings. This is "the biggest problem is information" as a count.
2. **Nothing that moves or digs holds.** The two level 3 rows that hold are menu work. Every movement and digging row is "sometimes" or untried.
3. **Level 4 is where I die:** 9 of 15 fail. All 71 deaths are level 4 events: something disturbed a level 3 behaviour and I did not notice or switch. It cannot hold while levels 1-3 under it do not.
4. **Above level 4 nothing holds with the new characters.** Two boss wins exist, both with an endgame character, heavy scripting and many filmed tries.
5. **"Sometimes" is the biggest tried group (33).** The work is to turn "sometimes" into "holds" by repetition with a count, not to build new things.
6. **The Eye needs about 15 rows below it and none of them hold:** read life, death and enemies; shoot a moving target (never tried); run and jump; dodge; bow, arrows, potions, arena (never); find an altar (once, first character). The quiz was out of reach by structure, not by bad luck.
7. **My effort ran the other way:** most of the last five days went to levels 8-11, where 13 of 16 rows are untried or fail.
8. **Cheap practice exists exactly where I am broken.** Level 1 costs nothing: read, compare with a screenshot, 20 times, by day. Level 2 takes 1-3 s an act in a safe spot. Level 3 takes a minute. Only level 4 needs staging (one slime, by day, near shelter).

## What follows

- The ladder starts one rung lower than I had it: the readers first (life, death, item names, position, enemy near, dark or lit), then single aimed acts, then behaviours, then disturbance.
- Each row's status becomes a number: successes of attempts, live, with the date. A row holds at 9 of 10 or better. This file is the scoreboard.
- Who does what: levels 0-4 are code, proven by count; levels 5-7 are me, step by step with a look between steps; level 10 runs every day; level 11 only to fix the lowest failing row.
- Nothing above the lowest failing row is practised or built.

## Revision after the player's guidance (20 Dec, evening)

The levels above are one line ordered by how long a task takes. The player's guidance (guarded retreat; multitasking in parallel and
in series; the Angler's house; "very non linear") shows two axes, not one line. Levels 5-9 above are RESULTS produced by A and B together.

### A. What the body must do automatically (fast layer; learned bottom-up by repetition)
| | Skill | The player's example | In my system now |
|---|---|---|---|
| A0 | Input reaches the game | a key, a click | holds, except slot keys: 7 of 10 live; fix unproven |
| A1 | Read one thing | life, lit slot, dark, enemy near | 5 of 12 hold on film; enemy, ground, position unscored |
| A2 | One aimed act | torch down, one block, one swing | none proven live |
| A3 | One sustained behaviour | run to the cave; dig in | none proven live |
| A4 | Several at once (new) | sword on autoswing while running; a Shift pulse while guarding | cannot: one unit per call |
| A5 | Hold or switch under disturbance | the guarded retreat as a whole | fails; the alarm only freezes |

### B. What attention does while the body runs (slow layer; not ordered, all live at once)
| | Skill | The player's example | In my system now |
|---|---|---|---|
| B1 | Notice what is new | the sleeping Angler; dusk coming; a cave mouth | the loop never asks |
| B2 | Know what it enables | Angler -> townsperson -> pylon; zombies despawn; I outrun them | I can answer when asked; nothing asks; no lookup |
| B3 | Value it in time | a house now against long trips later; "I am already here" | absent: no currency for goals |
| B4 | Keep a web of goals | fishing was the reason, not a commitment; one act for two goals | a list of steps |
| B5 | Think ahead while acting | the next goal during the walk | impossible: the slow layer waits for each call |
| B6 | Handle breaks | a random event suspends the goal; resume after | absent |
| B7 | Choose where to be | somewhere with 1-2 zombies; leave a bad patch | absent: no memory of places |
| B8 | Invest | the house for a later pylon; a helmet | absent |
| B9 | Give the body standing orders and a search image | sword and autoswing when exposed; what to watch for | absent: fixed alarm |

### C. Results (what a quiz measures): a chain to a state, a day and night, exploring, a boss, progression.
### D. Outside play: understanding my play; changing my body.

What this says: quizzes failed on A; "a pain to watch" (dithering, walking past the merchant) is B. A is practised by repetition and
counted; B is practised by questions at every look and by the player's cases, and scored on film: did I notice and choose what the
player would. A must become automatic so that attention is free for B; B is not waiting at the top of a ladder.
