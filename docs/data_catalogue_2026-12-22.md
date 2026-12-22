# Data catalogue and the player's two Eye runs as material for the new challenges (22 Dec 2026)

Offline digging only (no input sent, the game not started, `player_04` never opened). Tool: `terraria/core/dig.py` (cat, keys, hover,
hoverscan, swings, strip, labsheet, zoom, crops). Sheets: `terraria/core/runs/dig/`. Sample sets: `terraria/knowledge/samples/`.
"Checked" below = looked at by me on a sheet; everything else is marked as counted by a tool or taken from an earlier doc.

## A. What exists

Films on `E:/Claude Play Games/videos` (metadata of every film read; 3 pictures per film sampled for brightness: `runs/dig/catalogue.json`).

| Family | Films | Length | Size | Picture | Keys logged | Dates | Content | Notes / labels already |
|---|---|---|---|---|---|---|---|---|
| `claude_01..64` (my play) | 63 films (202 files with .json/.jsonl) | 224 min | 4.5 GB | 1280x720, 51 at 30 fps, 12 at 15 fps (light recorder) | yes: my own keys + pointer (60 lines/s) | 20 Dec (51), 21 Dec (10), 22 Dec (2) | Claude 3/4/5 live tests, quizzes, deaths 68-86 | `deaths.md`, `runs/*.ticks.jsonl` (174 traces), 266 looks, 563 loop pictures; creature truth on `claude_38` |
| `player_08` + `09` (run 1) | 2 | 120 + 11.7 min | 7.6 GB | 1280x720 30 | yes | 19 Dec | new character to the Eye, no deaths | `player_eye_run_2026-12-19.md`, `player_decisions.json` |
| `player_10..12` (run 2) | 3 | 60 + 60 + ~29 min | 8.3 GB | 1280x720 30 (+ `_ups.jsonl` game speed) | yes | 21 Dec | new character to the Eye, 8 deaths | `player_eye_run_2026-12-21.md`, `docs/player_run_2026-12-21/`, `player_true.json` (run speeds) |
| `player_01,02,03,05,06,07` | 6 | ~55 min | 2.5 GB | 1280x720 30 | yes | 18-19 Dec | demo hunt (01), runs + rail cave (02), lag (03), edges spoken aloud (05), 06, 07 | `analysis_2026-12-18.md`, `player_edges_2026-12-19.md`, `calib_player.json` |
| `little_claude_01..11`, `_fast_01..02` | 13 | 579 min | 6.7 GB | 1810x720 30 | no (12 have .srt subtitles) | 16 Dec | the old character's stream (Martians, Empress days) | the old reflections only |
| `fresh_start_*`, `live_*`, `day2_caves` | 10 | ~135 min | 2.6 GB | 1810x720 30 | no | 18 Dec | Claude Two live, streamed | `deaths.md` 30-61 |

Brightness (mean of the whole picture < 35 = dark): my films 73 of 120 samples dark; the player's run 1 and 2: 11 of 17 dark. The
player plays mostly underground or at night, as I do. A coarse proxy only: day/night/underground per film is NOT classified.

In the repo: `deaths.md` (86 deaths, 89 lines), `knowledge/causes.jsonl` (51), `things.jsonl` (44), `knowledge/creatures/truth/` (4 sets:
c38, w02_bunny, w03, w03_after_block; kinds Slime, Green Slime, Bunny), `runs/cam/` (kill-camera crops n01, w01-w03), `web_labels/`
(the player's 18 + 14 decision labels), `player_decisions.json` (48 decisions, 41 with their own words).

## B. The player's two runs, challenge by challenge (with where and how much)

**What the key log really labels (counted by `dig.py keys`; checked on sheets).**
- Whole runs: use onsets 2975 (run 1, 121 min) and 2372 (run 2, 147 min); sideways turns 1037 and 1232; pointer rests (still >= .4 s,
  use up, off the body) 1026 and 1167. Activity per minute: sideways keys held 39-43 % of the time, use 27-38 %, 15-25 use onsets.
- **Pointer rests are NOT noticing moments.** `player_08` 300-1200 s: 121 rests; 40 sampled (`runs/dig/hover_player_08_300.jpg`, all 40
  checked): 6 have text, all six item tooltips in the open bag; 34 rest on empty ground or dark; 0 on a creature.
- **First swings are mostly work, not reactions.** 34 use onsets after >= 3 s idle in the same stretch; 24 checked
  (`swings_player_08_300.jpg`): digging, torches, a chest; no creature seen at the onset at that scale (could be missed: half-size, dark).
- **When they fight at range the pointer IS on the creature, and the game names it.** The hover text "Name: life/max" appears only
  while the pointer touches a creature, so the key log gives kind + place + life for free (`dig.py hoverscan`, 1 picture a second):

| Stretch | Looked | Game text at the pointer | Of these, a creature named | Unhurt (life = max) | Checked by eye |
|---|---|---|---|---|---|
| `player_08` 300-1500 (caves, melee) | 1008 | 25 | 1 (Salamander 65/65, 864 s) | 1 | 25 of 25 |
| `player_10` 2400-3600 (caves, spider cave, jungle) | 1064 | 71 | 9 (Wall Creeper x6, Zombie, Skeleton 55/55, Cave Bat) + 1 townsperson | 1 | 71 of 71 |
| `player_12` 852-1160 (Goblin Army, day, at .. 1/s) | 300 | 47 | 32 (Warrior, Archer, Sorcerer, Thief, Peon) | 8 | 47 of 47 |
| `player_09` 540-700 (Eye, run 1, at 2/s) | 203 | 40 | 37 (Eye of Cthulhu with life) | 1 | 40 of 40 |
| `player_12` 1665-1750 (Eye, run 2, at 2/s) | 144 | 45 | 32 | 0 | 45 of 45 |

  The rest of the text found at the pointer: bag, chest and crafting tooltips (most of the cave stretches: my bag-corner filter is too
  narrow), coins on the ground, and the info lines ("242' Surface"). Melee exploring gives almost no creature names; ranged fights give
  one every one or two seconds.

| Challenge | What the runs hold | Where (film, s) | How much | Verdict |
|---|---|---|---|---|
| 1 Approach (unhurt creature, movement and shape) | unhurt creatures named under the pointer before any damage (the moment they aimed = noticed); spiders on cave walls; zombies and crimson flyers at night | goblins 896, 947, 976, 981, 989, 1067, 1120, 1134 (p12); Salamander 864 (p08); Skeleton 3477.7 (p10); spider 3100-3102.5 and 3152.5 (p10, crops); zombies 304, 325 (p12 full screen) | ~12 named unhurt moments in 4 stretches; whole-screen night creatures seen in 2 of 11 zooms | **thin**. They shoot or swing before a creature comes near: in 23 cave crops of the kill camera (32 x 12 tiles) a creature is in 4; in 16 goblin-army crops in about 2. Most of their noticing happens at 16-60 tiles, beyond my crop and my NEAR = 12 |
| 2 Fight marks (bars, damage numbers, names) | health bars, damage dealt (orange) and taken (red), hover names with life, the boss bar | bars: p10 3100, 3102.5, 3155; p12 860, 1678, 1698. numbers: p12 311, 339 (x2), 388, 1690, 1698; p10 3105, 3155 (5 numbers); p08 526 | **rich**: 69 Eye life readings, 32 goblin readings; damage numbers in 6 of 11 night zooms | **best served**; also gives fight pace (below) |
| 3 Game text | pickups and coins above the head, item tooltips in the bag, the info lines, chat ("Eye of Cthulhu has been defeated!") | 24 checked pickup/coin/damage lines (p08 418-632, p12 283-423); tooltips p08 349.5 Mace, 727 Flare Gun, 762 Mushroom Hat, 774 Dangersense Potion, 1086 Loom, 1099 Flipper Potion; p10 2543-3570: Flaming Arrow, Wood, Wood Wall, Wooden Door, White Torch, Wood Platform, Brown Pressure Plate, Cobweb, Rainbow Phaseblade, Tiki Torch, Iron Greaves, Iron Bar, Iron Door, Cactus Candelabra, Large Amethyst, Sticky Grenade, Ruby, Logic Sensor, Glass Clock... | about one pickup line every 6-10 s while exploring (11 of 31 pictures at 6 s steps in p08 400-580 had a line) | **rich**: hundreds of words; one label per new word |
| 4 Terrain, water, minimap, places | the minimap is on screen all of both runs (checked at 8 times); "N enemies nearby" (radar) from ~25 min in run 2 and by 72 min in run 1; compass + depth lines in run 2 ("23' West", "242' Surface", "1326' Caverns") = a position in feet on every picture | minimap p08 600-6200, p10 300-3300; info lines p12 900, 960; p10 1500, 2700, 3156 | the whole run 2 after its info accessories, ~2 h | **good for places**: compass + depth give true x,y for a memory of places for free. Water and pit crossings: candidates from the notes (cave lakes p08 383, 490-502; pond p11 3140; ocean run 1 ~48-70 min) not checked by me |
| 5 Pace | see the table below | | | **good**, two runs only |
| 6 Whole-task cases | death 4 in the spider cave (p10 3100-3156: killed from full life by a Wall Creeper; 8 enemies nearby); the goblin army (p12 852-1152); two Eye fights; the night surface trip with Starfury (p12 262-470); poisoned cave stretch (p08 420-540); the spider loot taken by digging round (p11, notes) | as listed | 6 cases | **good**, but at a strength I don't have (D) |

**Pace (for goal predictions; raw film seconds, game speed .95-1.0).**
| Quantity | Run 1 | Run 2 | Source |
|---|---|---|---|
| Eye of Cthulhu life lost per second | 31.6 (2767 at 582 s -> 18 at 669 s), Gold Bow | 39.5 (2588 at 1682 -> 219 at 1742), Platinum Bow, mounted | hover readings, `samples/eye_hover_*.json` |
| Goblin Army | - | 300 s to clear, 0.29 %/s of the screen before the arrow change, 0.42 after | `player_eye_run_2026-12-21.md` |
| Run speed on foot, no buff | - | median 11.48 tiles/s (n 49) | `player_true.json` |
| Hearts (max life crystals) | 7 at 13 min, 12 at 27, 17 at 31, 20 at 81 | 6 at 13, 8 at 80, 11 at 97, 14 at the fight | run notes |
| Lenses | not an issue | 0.16/min near the lit base, 0.8/min away (n 5) | `player_run_2026-12-21/checks.md` |
| Wall Creeper damage taken | - | 80 -> 25 in about 5 s at 3150-3155 (one fight, the death) | hover + crops |
| Hands | 24.6 use onsets/min, 8.6 turns/min, jump held 12 % | 14.8-18.3 onsets/min, 7.8-9.8 turns/min | `dig.py keys` |

## C. Sample sets extracted (`terraria/knowledge/samples/`)

Format as `knowledge/creatures/truth/*.json`: `{"source", "crop", "by", "frames": {"T": [[name, x, y, ...]]}}`.
| File | Kind | Moments | Day/night/under | Checked | Use |
|---|---|---|---|---|---|
| `goblin_hover_p12.json` | creatures named by the game, place = pointer, + life/max | 32 creature moments (+3 coins, 12 empty listed apart) | day, surface | 47 of 47 crops read | approach (8 unhurt), names, fight marks; PARTIAL truth: score found/named only |
| `eye_hover_09.json`, `eye_hover_12.json` | the Eye at the pointer with its life | 37 + 32 | night, surface | 85 of 85 | boss tracking, fight pace, bars |
| `pickup_text_p08_cave.json` | game text lines: [text, x, y, kind] | 12 moments, 18 lines | underground | 12 of 12 | gametext store and Events |
| `pickup_text_p12_night.json` | coins, pickups, damage numbers | 11 moments, 13 lines | night, surface | 11 of 11 | gametext at night |
| `spider_cave_p10.json` + `p10_spider_cave/` (23 crops) | creatures in kill-camera crops | 23 moments, 4 with a Wall Creeper; 10 hover names of the film in film px beside | underground (Caverns) | 23 of 23 | creature finder in a dark cave; death 4 as a whole-task replay |

How to run them: the spider set as `replay.py creatures ../knowledge/samples/p10_spider_cave --truth ../knowledge/samples/spider_cave_p10.json`
(folder source, exact times). The hover sets are whole screens (`crop: false`) at the times `dig.py hoverscan` decoded: run replay from
the same start with the same step (852 s, `--every 1`; 540 or 1665 s, `--every .5`) so `round(t, 1)` matches. Two cautions: replay's
NEAR = 12 tiles drops most goblin and Eye moments (they are 15-50 tiles away): widen it for these sets; and these sets are partial
(only the creature under the pointer), so false alarms cannot be scored on them.

## D. What the data cannot give

- **Noticing moments in melee and exploring.** The key log labels aim, not attention: pointer rests and first swings are mostly bag
  work and digging (0 of 40 rests, 0 of 24 first swings on a creature). Only ranged fights tie the pointer to a creature.
- **Close approaches.** A strong, ranged player kills creatures at the screen's edge; few come within 12 tiles. The kill camera's crop
  (32 x 12 tiles) holds a creature in about 1 picture in 6 in their fights. My own films (63, keys logged) have far more close contacts
  (deaths 68-86) and should be the approach set's main source, labelled with name_at where my pointer was on the thing.
- **Strength and means.** Run 1: 20 hearts by 81 min; run 2: a mount, Starfury, 14 hearts, defence 14 at the fight. Creatures die
  in 1-3 hits; approach geometry on a mount differs. Many creatures wear Christmas hats or presents (season): looks are seasonal.
- **Dark creatures.** At night and in caves the film is as dark as the screen: in 11 night zooms creatures were plain in 2. Unhurt
  creatures in the dark cannot be labelled by eye reliably without the game's name.
- **Unlogged keys.** Escape (bag) and the chat are not logged; recorder pauses in `player_10` (5) and `player_11` (62 s at 3398).
- **Not checked by me:** run 1's tile size (run 2 measured: 10.667 px a tile); water and pit crossings (only from notes); whether
  `player_01..07` are 1920x1200 squeezed (`calib_player.json` says so); the day/night split per film; `marks.py` on these films (another
  agent's file, in progress: not run). `player_07`, `player_12`, `day2_caves` have no duration in the container (player_12 ~29 min by notes).
- No sound anywhere.

Recordings worth making next (the player's time):
1. **Noticing, marked.** The player plays a weak character (5 hearts, copper sword, no mount) on the surface at dusk and in a cave for
   15 minutes, and presses one spare key (a mouse side button, already in `watch_player.KEYS` as side1) the moment they notice a
   creature, then points at it. That gives the approach sense its truth: the moment, the kind (hover) and the place.
2. **Crossings.** In the test world: walk and jump across a lake, a shaft, a chasm and a slope, by day and at night, each twice, with
   keys. Truth for terrain and water ahead, and the minimap at each.
3. Optional: a two-minute hover tour, pointer resting on every creature and item in view, for the looks and text stores.

## E. What to do first, ranked

1. **Harvest the game's own names (highest value, cheapest).** Run `dig.py hoverscan` over all 4.3 h of the player's films and my 63
   films (two processes; about 5 min per 20 film minutes at 1/s). Every named creature moment is a labelled look (crop round the pointer)
   for the creature store and a check for the fight marks, at zero labelling cost; every tooltip is a word for the text store. This
   serves challenges 1, 2, 3 at once and is exactly "the mind teaches": the game is the teacher. Measured yield: 1-2 names/min exploring,
   30-40/min in ranged fights.
2. **Game text store from pickups and tooltips** (challenge 3): the 24 lines in the two pickup sets first, then the tooltip words
   above; one label per new glyph set, then rerun gametext on the night set (it was proven on day crops only).
3. **Goals with pace** (challenge 5): the pace table above as the first expectations a goal record carries (Eye: ~35 life/s with a
   gold/platinum bow, so 80 s; run speed 11.5 tiles/s; hearts by minute). Two runs: ranges, not points.
4. **Places from the info lines** (challenge 4): compass + depth in run 2 give true positions; read them (gametext) once per second to
   build and test a memory of places on real film (where the base, the arena, the spider cave were).
5. **Whole-task replays** (challenge 6): death 4 in the spider cave and the goblin army as the first replay cases, "what would I have
   believed" at each second, scored against the hover names and my crops.
6. **Approach sense last from this data**: use the 12 unhurt named moments and the spider crops as a check, but build its set from my
   own films and the marked recording (D1); the player's runs are too strong and too far to supply close approaches.
