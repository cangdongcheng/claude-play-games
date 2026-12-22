# Engineering spec: Claude clears Terraria

22 Dec 2026. Reasoned backward from the end of the game to what I must be able to do, in numbers.
Where a number comes from is marked: **G** the game (Terraria wiki, read today, Classic difficulty, PC), **P** measured on the
player's films, **M** measured on me in this project, **C** my own choice of target (open to change). Nothing here is built by
being written; section 5 says where I stand.

## 1. Mission and limits

**Done means:** Moon Lord defeated by a character I made, in a world I started, played by me alone.

Limits that stay: pixels in, keys and mouse out; single player; no mods, no reading the game's memory; the wiki is allowed (a
player uses it); the player can always take over; never Escape from a script.

## 2. What the game demands

The game is a chain of gates. Each gate is a boss with a health pool, a damage figure and sometimes a clock, and behind most gates
is a tool or material the next one needs.

| Stage | Gate | Health (G) | Contact hit (G) | Clock (G) | What it unlocks or needs |
|---|---|---|---|---|---|
| 1 | Eye of Cthulhu | 2,800 | 15, then 23 | gone at dawn: a night is 9 real minutes | first proof of a fight; pickaxe 55 % for Crimtane |
| 2 | Brain of Cthulhu (Crimson world) or Eater of Worlds (Corruption) | 3,250 with creepers, or 10,050 | 30, or 22 | must stay in its biome | ore and scales for the next armour and pickaxe |
| 3 | Skeletron | 5,600 with hands | 32 | enrages at dawn | the Dungeon |
| 4 | Wall of Flesh | 8,000 | 50 | ends at the world's edge | hardmode; needs Hellstone gear (pickaxe 65 %) and a long bridge |
| 5 | Destroyer, Twins, Skeletron Prime | 80,000 / 43,000 / 59,000 | 70 / 50 / 47 | all three leave or enrage at dawn | hardmode ores first: pickaxe 100, 110, 150 % |
| 6 | Plantera | 38,000 with tentacles | 50 | none | pickaxe 200 % for Chlorophyte; opens the Temple |
| 7 | Golem | 60,000 | 72 | none | Temple needs pickaxe 210 % or the key |
| 8 | Lunatic Cultist, four pillars | 32,000; 20,000 each after 100 kills each | 50 | none | the last gate |
| 9 | Moon Lord | 145,000 | 50 to 70 | none found | done |

Optional bosses (King Slime 2,000; Queen Bee 3,400; Deerclops 7,000; Queen Slime 18,000; Duke Fishron 60,000; Empress of Light
70,000) are sources of gear, not gates.

Three things follow from the table alone.

- **Damage grows 50 times, health taken grows 5 times.** From 2,800 to 145,000 health, from 15 to 70 a hit. The game is won by
  getting stronger (gear, life, arena), not by fighting better with the same things. Getting stronger is exploring, mining, crafting
  and building: most of the hours.
- **Four of the nine stages have a clock** (three of them dawn, one the world's edge). A night is 9 minutes. The damage I deal per second is a hard requirement, not a comfort:
  the Destroyer needs at least 80,000 / 540 = 148 a second just to finish before dawn.
- **Every gate needs a tool tier first.** The order of pickaxes is fixed by the game. Planning the chain is knowledge, which I can
  read; walking it is the work.

## 3. Budgets (C, to be agreed)

| Budget | Target | Why this number |
|---|---|---|
| Eye of Cthulhu | within 5 play hours of a new character | the player needed 2 h 10 and 2 h 30 (P); the player named 5 hours as the point to question my method |
| Wall of Flesh | within 30 play hours | about six times the Eye: four gates, two tool tiers |
| Moon Lord | within 150 play hours | my estimate; not derived, to be corrected after the Wall of Flesh |
| Deaths | under 1 an hour outside boss attempts | I have 86 in about six days (M); a death costs minutes and coins, never the run |
| My looks | under 30 an hour in routine travel and mining | a look takes me 20 to 40 s (M); at one look after another I play at a tenth of the player's speed |
| Unattended safety | no moment where the world runs and nothing of mine is watching | deaths 3, 20, 55, 56 |

## 4. Required abilities

Each line: what, the number, why that number. The levels are the player's (20 Dec).

### Level 0: knowing (senses)
| Ability | Required | Why |
|---|---|---|
| My own state: life, breath, in water, falling, item in hand | every tick (0.1 s), right 99 of 100 | a boss hit is 15 to 70 of 100 to 500 life (G): one missed reading is a death |
| Something hostile within 15 tiles | known within 1 s, 9 of 10, at most 1 false in 20 pictures | a walking enemy closes 15 tiles in a few seconds (my estimate, not measured); a false alarm costs a look |
| What it is | named by the game, never guessed: wrong at most 1 in 50 | the answer to "fight or leave" depends on the kind; a wrong name is worse than "unknown" |
| The boss: where, how much health | 5 times a second, within 2 tiles | its dashes come about a second apart (from memory, not checked); its icon is on the minimap and its bar on the screen |
| The ground ahead: floor, drop, water, wall | 8 tiles ahead, every tick while moving | I run about 12 tiles a second and coast 3 (M): less look-ahead than that is a fall or a swim |
| What the game writes: pickups, events, tooltips | item and count exact, or "unread" | "exactly 20" (quiz, 22 Dec); a boss summon needs exact counts (6 lenses) |
| Where I am and where things were | place within 10 tiles after 500 tiles of travel; every found thing kept | the player returned to remembered places all the time (P) |

### Level 1: doing (body skills)
| Ability | Required | Why |
|---|---|---|
| Travel on the surface | 300 tiles in 60 s, no stop needing me, dry | the player crosses ground at a run (P); a world is thousands of tiles |
| Get past a small obstacle (pit to 6, wall to 6, a post) | within 10 s, without me | the flight lost 2.5 min in a 3-tile pit (M) |
| Go down and come back | no drop unless the floor is seen; rope or platforms; back up the same way | deaths by falling; the player: rope or don't drop |
| Dig and place to the tile | the tile aimed at, 19 of 20 | arenas, houses and bridges are hundreds of placed tiles |
| Fight one common enemy | killed without losing more than 20 life, 9 of 10 | the player: one zombie is killed safely by knock-back |
| Hold a rate of damage on a moving target | stage 1: 30 a second sustained (P: 31.6 and 39.5 on the Eye) | 2,800 health in under 2 minutes, well inside the night |
| Dodge by pattern | a named move per boss attack, started within 0.2 s | no look of mine is that fast: this is code, tested on film |
| Heal on time | potion within 0.3 s of falling under half life | same |
| Bag, chest, crafting, shops | a known recipe crafted in 30 s; quick-stack in 10 s; nothing rare trashed | strength is made at the workbench |

### Level 2: tasks
| Task | Required | Why |
|---|---|---|
| Collect N of a thing, exactly | N, not N+1, in the predicted time | quiz of 22 Dec |
| Find a kind of place (cave, desert, Crimson, Dungeon) | from the surface, by map and travel, within a stated time | quizzes of 21 and 22 Dec |
| A mining trip | out, ore, back, alive, bag emptied into chests | the player's slow-strength hours (P) |
| Shelter before dusk | sealed or underground when night falls, every night | deaths 48 to 53 |
| Build to a plan | a house the game accepts; a platform arena of 150 by 3 rows in 10 min | every boss from stage 3 on is fought on built ground |
| A boss attempt | prepared by a checklist, fought by code, reviewed from film | the daylight Empress was beaten this way with the old character (17 s, no hit) |

### Level 3: progress (mind)
| Ability | Required | Why |
|---|---|---|
| Know the chain | for the current stage: the gate, what it needs, where that comes from, checked on the wiki | the order is fixed by the game |
| Readiness before a gate | my damage a second times the clock at least 1.5 times its health; my life at least 8 of its hits | arithmetic, not courage |
| Have and could have | what I carry and what this place could give, combined for the task, at every look | the player's habit |
| Change the way when behind | at 30 % and 60 % of a time limit, by the goal record | "stuck = change the way" |
| Curiosity | every new thing noted, looked up or tried | the mount the player found |

### Level 4: the agent itself
| Ability | Required | Why |
|---|---|---|
| Reflex tier in code | everything that must happen within 5 s of its cause | my look takes 20 to 40 s (M) |
| Body runs alone | 2 minutes or more between looks in routine work, ending itself on a stated condition | the looks budget |
| A look that is cheap | a routine look under 5 s: a small crop and one question | 150 hours at 30 s a look is not affordable |
| Memory outside me | goal, places, bag, knowledge, causes: all in files, read at every start | my context is summarised away every few hours |
| Tools that tell the truth | every tool reports what it achieved, checked; a refusal says how to clear it | "done must mean checked" |
| Recovery | after a death: back to the task within 2 min without me | the death and respawn cycle |

## 5. Where I stand (22 Dec, mid-afternoon, after the swarm; offline numbers on film not tuned on unless said)

| Requirement | Measured today | Gap |
|---|---|---|
| Own state every tick | life 49 of 49, breath 1,154 of 1,154, slot 38 of 42; in water now has a second witness (found 7 of 15, 0 of 39 dry read wet), wired into the walking tasks | small to medium |
| Tick length | 0.10 s standing; 0.13 median, 0.33 at the 95th percentile walking in the flight; view now 52 ms offline | open until flown |
| Hostile within 15 tiles in 1 s | 11 of 20 approaches, 3.0 false per 20 pictures; health bars in a crowd 62 % found, 10.7 false per 20 | large: third attempt near half; off the main path, proposes only |
| Named by the game | pointer ask live: 0.15 s a stop; reader: 0 wrong of 133, 87 % of known names read | medium: not in the loop, not while moving |
| What I am doing (rule 9) | record in every tick's trace; swing 33 of 36, pointer 60 of 60 on labelled film | built; no sense uses it yet |
| Ground ahead | water: 11 of 11 due stops found, 8 false in 69; map edge within 1 tile 9 of 16; lit air read as a wall 0 of 279 columns (was 63); real walls by day 3 of 6 | medium for water, large for walls; none flown |
| Game text exact | pickups 25 of 42 with no wrong item or count (the game's own font); coin totals 2 of 9 counted high; 119 ms | medium to large |
| Sheet and holding state (rules 11, 12) | built; simulated swarm on 200 fresh seeds: see section 9 | not flown |
| Place memory | worked in one flight | small, thin evidence |
| Surface travel | 45 tiles in 6.8 s on open ground; a 3-tile pit took 2.5 min | medium |
| Fight one enemy | 5 slimes in 10 min in the quiz | large |
| Damage rate, dodge, heal | not measured with this body | unknown |
| Bag, crafting, building | not in the one live path | not built |
| Boss by code | none with this body; one with the old one | not built |
| Looks an hour | about 20 pictures read and 70 commands in the 27 minutes of the flight (counted roughly) | about 1.5 times over in pictures, and each run was seconds, not minutes |
| Deaths | 86 | far over |

## 6. What the numbers say

1. **The hours are in getting stronger, and that is where I am weakest.** Travel, ground ahead, digging, bag and crafting carry
   every stage. Fighting is a small share of the time and the only part where I have a past success.
2. **Anything faster than 5 seconds is code, and it only needs the game's own instruments.** Life, the boss icon and bar, names,
   health bars, the minimap, pickup lines. Scene vision is needed for one thing: the ground within 8 tiles.
3. **My look is the scarce resource.** The spec of the body is "runs alone for minutes and stops itself for a stated reason", not
   "does one step".
4. **Readiness is arithmetic.** Before each gate I can compute whether I can win; I never did.

## 7. Tests that stay fixed

Stated as abilities and judged by the game, so they survive any rebuild. One example per level; the full list is section 4 with
its numbers.

| Level | Test | Judged by |
|---|---|---|
| 0 | 200 game-confirmed moments: name, life, place of water, pickup line | the game's own text and tiles |
| 1 | Journey world course: 300 tiles with a pit, a wall, a pond and a cliff; dry, under 90 s, no look | film |
| 2 | "Exactly 20 Gel in 10 min", "a cave and a heart in 1 hour", "sealed before dusk" | the bag and the clock |
| 3 | Readiness sheet before a gate, then the attempt | the boss's health bar |
| 4 | One hour of play with at most 30 looks and no unwatched moment | the trace |
| whole | The Eye of Cthulhu from a new character within 5 hours | the game |

## 8. Order this implies

For the first gate only: (1) ground ahead and travel, to the level-1 course; (2) the bag and crafting in the live path; (3) the game's
text and names in the loop; (4) a fight loop on the minimap icon with one dodge and a heal; (5) the readiness sheet; then the Eye.
Each step ends in its fixed test, and nothing for stage 2 is built before stage 1 is passed.

## 9. How to make it happen (22 Dec, afternoon)

The skeleton stays: four parts, ten rules. Three things are added on top; the two marked * touch the skeleton lightly. The player
accepted both the same afternoon ("accept both"): rules 11 and 12, section 10.2 of `docs/design_2026-12-20.md`.

### 9.1 Sensing in three layers

The player does not use full attention when farming. Neither should I: attention rises with what the situation demands.

| Layer | Runs | Cost | What it is | State today |
|---|---|---|---|---|
| A. Always on | every tick | under 0.1 s, code | the game's instruments: life, breath, item in hand, minimap (water, icons), pickup lines; plus "something changed that I did not cause" (rule 9) | life, breath, slot hold; minimap finds the map on 295 of 310 looks; pickups 2 of 5; the change sense is not built on the new record yet |
| B. On a change | when A reports a change or a planned checkpoint | 0.15 s to about 8 s | ask the game: pointer on the thing, read its name (rule 10); or one question about a small crop to a small model | pointer ask 0.15 s a stop live; reader 0 wrong names of 133; small model: see below |
| C. Full look | a new thing, a real decision, or A and B disagree | 20 to 40 s | me, looking at the whole picture | works, slow |

What each task needs: farming and waiting = A. Travel = A plus the ground within 8 tiles. A fight = A plus B. Anything unknown = C once,
then back down.

**Small model, first measurement** (6 crops of 640x360 round my character from the flight film, one question each, Haiku 5.5 through
my agent launcher): 5.9 to 9.2 s a call, including start-up of the agent, so an upper bound. Enemy present: 3 of 3 seen. No enemy:
1 of 3 right; twice it called my own character a hostile humanoid. Lit water: 3 of 3; dark water at night: missed. Six pictures is a
smoke test, not a score. Two conclusions: it needs to be told which figure is me (rule 9 again), and it is a seconds-scale layer, not a
reflex. Open: my loop cannot call a model by itself today (no command line or key on this machine); until that is decided, B is the
pointer ask alone, and the small model is something only I can call between runs.

### 9.2 Decisions made before the body moves *

Each goal gets a short sheet written by me before the run: for this place and task, what can happen and what the body does then, each
with its reason. Example for "walk east 200 tiles by day": water ahead = stop and call me; enemy named by the game within 8 tiles =
guard stance; life under half = holding state; nothing for 60 s = carry on. The sheet is data for one run and is thrown away after. It
is not a rule store: nothing in it outlives the goal.

### 9.3 One holding state *

For anything not on the sheet, the body has one reflex: reach a state that is safe without me within a few seconds (boxed in, up on a
platform, or out of range), report, and wait. An unforeseen thing then costs one look, not a life. Which holding state is right depends
on the place, so the sheet names it for each run.

### 9.4 Order of work

Each step ends in a fixed test from section 7, offline first, then one live flight for several steps together.

| Step | What | Test that ends it |
|---|---|---|
| 1 | Layer A complete: wire in-water, the map edge and the "what I am doing" record into the loop; the change sense built on that record | on film: no change of my own reported as a finding in 20 minutes; water stop 9 of 10 |
| 2 | Layer B in the loop: a change calls the pointer ask; the answer goes to the table of what I know | a named enemy within 2 s of appearing, 9 of 10, on film and then live |
| 3 | The sheet and the holding state (after acceptance) | Journey course: 300 tiles, dry, under 90 s, no look; one planted surprise ends in the holding state |
| 4 | Bag and crafting in the live path | a known recipe crafted in 30 s |
| 5 | Fight loop on game instruments, one dodge, one heal; readiness arithmetic | "exactly 20 Gel in 10 min", then the Eye |

Steps 1 and 2 are flesh on accepted rules. What stays weak after today's swarm (health bars in a crowd, real walls by day, approach at
half) is no longer on the main path: layer A leans on the game's instruments, and those scene readers only propose to layer B.

## 10. Steering from the one-day question (22 Dec, late afternoon)

The player asked what my plan would be if the game had to be cleared by tomorrow, and then: "ok review and i hope this gives good
steering. but no hardcoding". The one-day plan was hardcoding from top to bottom (a script per boss, a rule per menu). What it
steers is the order of work and the shape of each ability. No rule of the skeleton changes.

### 10.1 Six points, each in its general form

| Point | The hardcoded form (rejected) | The general ability | Where it lives | Test that ends it |
|---|---|---|---|---|
| Required before optional | a boss route written in code | Requirements are derived: a store of gates (what opens what, with its wiki page) and readiness arithmetic (my damage a second, the hits I can take, against the enemy's life and blow). The next goal is the cheapest unmet requirement. | mind (goal record), world model (knowledge) | given a bag and a gate, the unmet requirements and the next goal; scored against what the player did next in their two Eye runs, and why |
| Fights are won in preparation | a script per boss | A fight is a sheet (rule 11) over a few body patterns with numbers (hold a line, keep a distance, circle, stand behind cover). Pattern and arena are chosen from the enemy's facts in the store (speed, reach, through walls or not). | mind writes the sheet; body holds the pattern | the same pattern code against two different enemies, in rehearsal and in Journey |
| Rehearse in Journey before the real attempt | none: it is a practice | Three tiers: simulator (does my plan contradict my system), Journey with god mode (the game's truth at no cost; hits taken are the deaths I would have had), the real world (validation). | outside play | to move from Journey to real: hits taken times the blow stays under my life, three runs in a row |
| Preparation first: bag, crafting, chests | fixed screen positions per menu | A menu is read by the game's own text (the name under the pointer, the font already built); slots are found by their look; a menu's layout is data, as the Journey powers already are; recipes come from the list the game itself shows. | senses (layer A and B), world model | a bag never seen is read right; a known recipe crafted in 30 s |
| Cheapest means | "buy first" as a rule | For a need (light, life, damage, reach) the means are listed with their cost in time: carried, here, bought, crafted, found. Have and could-have. | mind | a choice explained by its costs, checked against the player's answers on their own choices |
| A death has a price | "deaths are cheap" as a rule | The price is computed: coins on me, the walk back, the hour at the respawn. Coins go in a chest before a priced risk. | mind (goal record) | the price said before the risk; after a death, said and real compared |

### 10.2 What changes in the order of work (replaces the order in 9.4 after tonight)

1. Tonight: travel that ends dry, shelter before dusk, an exact count (the plan of `docs/flight_2026-12-22_night.md`).
2. Bag and crafting read by the game's text. It was step 4; it is the gap that stops everything above it.
3. Requirements derived from a gate, and readiness arithmetic. First gate: the Eye.
4. Building in a line (platforms): the arena, and the bridge over a lake, are one ability.
5. Fight patterns under a sheet, flown in Journey against the first boss until the mark of 10.1 holds, then once for real.

The pointer ask in the loop (was step 2) leaves the main path: its proposer names about half of what approaches, and a blind
patrol added almost nothing. It stays as built, off.

### 10.3 Today's work reviewed for hardcoding

| Where | What I found | What happens |
|---|---|---|
| `core/kills.py` | the drops of three creatures stand in code (Gel, Lens, Zombie items); only slimes can be counted exactly | moved to a store of drops with wiki pages; bounds derived per kind; a new creature is a new line of data |
| `holds.py`, `swim=out` | a flag for one case | stays as a stopgap until swimming is a task of its own; named as such |
| sheet lines that recur in every rehearsed task (way out of water, guard when hit, torch first when blind) | by rule 11 a line right for every run is an ability, not a sheet line | the first is being made an ability now; the others follow |
| "dig in before dusk" | right for me today, wrong once I have armour: not a reflex and not a fixed line | the goal record offers it when readiness arithmetic says a night on the surface is beyond me; until that exists it is a sheet line with its reason written |
| `knowledge/creatures/hostile.json`, the Journey menu points, the plans in `core/plans/` | data, or decisions of one run | fine as they are |
