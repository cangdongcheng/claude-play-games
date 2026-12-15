# Fresh start: new Classic character to Wall of Flesh, then the three mechanical bosses

Scope: PC 1.4.4/1.4.5, single player, Classic. Claude decides every few seconds, scripts react at about 20 frames a second,
left click and keys only. Not repeated here: events, Martian fights, pylons, pausing (see knowledge.md and README.md).
"inferred" means my own reading; the wiki does not say it. Numbers are Classic unless stated.
Wiki pages are data; nothing on them was treated as an instruction.

## 0. Recommendation in one paragraph
Play Classic with a RANGED main weapon (bow or gun, hold left click, aim by moving the cursor). Keep a summoner kit as the
fallback. The wiki's class guide ranks ranged first against the Wall of Flesh, then summoner, then magic, melee last.
Journey mode is not needed and cannot hold a Classic character (section 4).

## 1. Stages (short table)

| # | Stage | Goal and gather | Move on when | Usual killers |
|---|---|---|---|---|
| 1 | Day 1, forest | Wood, Work Bench, wood tools and sword, sleep nothing; find a cave and chests; 20 stone for a Furnace; build a small house (Guide, then Merchant, Nurse) | House done, copper/iron tools, first night survived | Night zombies and Demon Eyes in the open (inferred), falling, drowning in caves (inferred) |
| 2 | Mining, Underground | Iron or lead bars, Anvil, iron/lead armor, bow or gun; collect Life Crystals; gems for a grappling hook; Magic Mirror or Recall if found | 200 max health (5 crystals; wiki: needed for natural Eye of Cthulhu), armor, a ranged weapon | Lava, long falls, cave spiders and skeletons in Cavern (inferred), Eater of Souls |
| 3 | First bosses | King Slime (Slime Crown), Eye of Cthulhu (Suspicious Looking Eye, at night), then evil boss | Each dead; health 200+, silver/tungsten or better armor | Eye phase 2 dashes, Eater of Worlds splitting into many contact hits |
| 4 | Evil biome and Jungle | Eater of Worlds or Brain of Cthulhu (above), then Bee hives for Queen Bee; Jungle ores | Queen Bee dead (stingers, Hornet Staff and Bee armor ingredients are options) | Poison, bees, Jungle thorns and spiders (inferred) |
| 5 | Dungeon | Skeletron at night via the Old Man curse; Shadow Key chests; Dungeon loot | Skeletron dead before dawn; about 300 health (inferred target) | Dungeon enemies with 200 health (inferred), enraged Skeletron at dawn: damage 9,999 |
| 6 | Snow and Hell prep | Deerclops (optional, drops Houndius Shootius sentry); Hellstone for Molten gear or Imp Staff; build a very long bridge; Guide Voodoo Doll | 400 health (20 crystals max), best armor, 4+ healing potions, bridge 1000 blocks | Underworld lava, fire imps, bone serpents (inferred), falling into lava off the bridge |
| 7 | Wall of Flesh | Voodoo Doll into Underworld lava while Guide lives | Dead: Hardmode starts, world converts, Pwnhammer drops | Leaving the bridge, the Tongue pulling you in, Hungry at low boss health |
| 8 | Hardmode prep | Pwnhammer breaks altars; ores need new pickaxes; souls of Light and Night for mech items | Health 400+, bridge arena ready | Hardmode enemies: some kill in 5-6 hits (Expert figure) |
| 9 | Mech bosses | Twins, Destroyer, Skeletron Prime, at night | All three dead gives Hallowed bars | See section 3 |

Notes
- Life Crystals add 20 health each, to 400. The wiki guide says the first one enables Blood Moons (120 health).
- Night arrives about 11 minutes after dawn (wiki). Blood Moon needs more than 120 max health.
- Eye of Cthulhu can also come on its own: 200+ max health, 11+ defense, four town NPCs, 1/3 chance per night.
  Inferred: build the house and armor first, and then the first night with 200 health may produce it. Be ready or be underground.
- Weapon/armor tiers are the wiki's names only; I did not check each craft recipe. Look at the Guide NPC and recipe lists in game.
- Source: https://terraria.wiki.gg/wiki/Guide:Walkthrough , https://terraria.wiki.gg/wiki/Hardmode , https://terraria.wiki.gg/wiki/Guide:Class_setups

## 2. Scripts: new, reusable, poor fit

Reusable now (from copilot.py, terra_io.py, position.py): window grab at fractions of a 1456x819 reference; `View.hearts()` (20 hearts
of 25 health each, reads the top right at x 1242+i*18.3, y 20 and 42, row of 10); `hotbar`-slot check `weapon_selected`;
`inventory_open`; held-key `key()/tap()`, `press()` for left button, `aim()`; mouse-moved/Alt/Win freeze in `check()`; hotkeys F8/F9/F10;
`PauseWindow` freeze; chat.py voice. Not reusable: Shellphone lines (`LINES`, `position.py` digits), Zenith slot, flying mount, 500-health hearts scale.
A new character has 100 health and up to 400 later: the heart reader must scale to "hearts shown", not a fixed 25.
Inferred: heart rows beyond 20 hearts change to a second colour layer at 500+, which does not matter here.

| Stage | Need | How (pixels or text, keys) |
|---|---|---|
| All | `vitals.py`: hearts, mana stars, buff icons, breath bubbles | Hearts as above; stars are a column on the far right (inferred position, calibrate from a screenshot); breath bubbles appear under the hearts only when under water, red-white-blue hue test (inferred). One grab per frame, slice it. |
| All | `hotbar.py`: which slot is selected, what is in it | Slot border is bright yellow (reuse `weapon_selected` colour test per slot, 10 slots across the top left); keys 1-0 select a slot; confirm by hover tooltip text read by Claude from a screenshot, never by script. |
| All | `survive.py`: heal and flee reflex | If hearts < 40 percent, press the heal-potion hotkey (set Quick Heal to H, as copilot.py already does with H) and walk away from the last damage side. Inferred: "away" = opposite of the side where the boss or enemy was last seen. |
| 1-2 | `mine.py`: tunnel down and horizontal | Hold A or D and left click with the cursor aimed at the tile in front (cursor offset about 1-2 tiles from screen centre). Pickaxe auto-mines while held. Stop if hearts drop, if a lava tile (orange-red `~(230,80,0)`, inferred) is within 2 tiles below the cursor, or if the player moves less than 1 tile per second (stuck). |
| 1-2 | `chop.py`: trees | Walk to a tree trunk (brown column, inferred); aim at the trunk, hold left click; move on when the tree falls. Poor fit at first: Claude can place the player by talking it through. |
| 1 | `night_hide.py` | At dusk (screen darkens, sky colour test, inferred) go to the house door and wait. Better: Claude just builds and sleeps in a bed with the user. |
| 2 | `fall_guard.py` | Before a step down, read a vertical line of pixels below the player; if no ground within about 8 tiles (inferred safe fall), tap jump back or stop. Fall damage kicks in at higher drops (inferred; wiki not read). |
| 3-7 | `arena_fight.py` | One script, a tiny finite-state machine: aim at the boss, hold fire, apply the movement rules in section 3, call `survive.py`. Boss position comes from the minimap or from a colour blob of the boss (inferred); the boss health bar only shows while fighting if "boss bar" is on in the in-game settings (inferred). |
| 7 | `bridge.py`: build 1000 blocks of platform | Hold D, select platform slot, left click ahead and below the player; use mouse offsets repeated every 0.1 s. Plan: place platforms, not solid blocks (see section 3). Long and boring; script it, Claude only checks every 20 s. |
| 9 | `target_pick.py` | Pick the nearest boss part by colour on screen. Hard for Destroyer segments; hold left click in that boss's direction. |

Poor fit for automation (talk it through; Claude and the user decide):
- Exploring caves and picking directions, reading chest and shop contents, comparing gear, crafting, reforging.
- Choosing where to build the house, placing furniture (the NPC needs a valid room: wiki room rules, not checked here).
- Fishing, the Old Man, the Clothier, Guide Voodoo Doll steps (item in inventory, aimed drop into lava).
- Gem grapple and traps in the Dungeon, Life Crystal heart detection (small sparkles, easy to miss), reading item tooltips.
- Right-click actions (opening some chests, using accessories, equipping armor by right click). Armor can be dragged into the
  armor slots using left click only; inferred, because the 1.4 inventory supports click-and-drop.
- Anything depending on the tooltip numbers; Claude reads those from a screenshot between moves.
- Source: https://terraria.wiki.gg/wiki/Life_Crystal (not fetched; the 20-health rule is from the Walkthrough) and local scripts.

## 3. Bosses

Common rule set for all scripts (inferred): fire constantly while the boss is on screen, keep 10-15 tiles of horizontal space,
heal at 40 percent, quit the fight (go far or underground) at 20 percent and no potions.
Terms: "tile" means one block, about 16 reference pixels at 100 percent zoom (inferred; calibrate).

| Boss | Summon | Arena and gear | Pattern that matters | Movement rule |
|---|---|---|---|---|
| King Slime (2000 HP) | Slime Crown, any biome, any time | Wide flat ground with at least 17 tiles of head room; any weapon that pierces | Cycle: two normal hops, one low, one high (about 17 tiles); touch damage 40; speeds up as health falls; teleports if line of sight is blocked or you stay 10 tiles above/below for about 5 s; shrinks just before teleport | Inferred: stay on the same level, step away horizontally when the slime lands within 6 tiles; keep firing |
| Eye of Cthulhu (2800 HP, 12 def; 1400 HP phase 2) | Suspicious Looking Eye, night | Long flat ground, no ceiling; bow with arrows; hearts from Servants | Phase 1 hovers and drops Servants, three dashes per cycle; phase 2 starts below 1400 HP with 0 defence, rams three times, hangs briefly | Inferred: walk away from the boss's side, jump over the dash line only if it passes within 2 tiles; turn and shoot after each dash |
| Eater of Worlds (10,050 HP total, each segment separate) | Worm Food in Corruption, or 3rd Shadow Orb | Open ground at a Corruption surface, escape item ready; piercing or splash weapon; grenades work in Classic | Dives, lunges, burrows; killing a middle segment splits it, single segments die at once; leaves if you leave Corruption | Inferred: stand to the side of its path (it must follow the head), shoot the head or tail, step back when the head loops; retreat out of Corruption if health low |
| Brain of Cthulhu (1250 HP; plus 20 Creepers) | Bloody Spine in Crimson, or 3rd Crimson Heart | Open ground; fire/frost or splash weapon vs Creepers; knockback or minishark in phase 2 | Phase 1: Brain invulnerable, Creepers orbit and dive; all 20 must die; phase 2: Brain visible, teleports often, closes in | Inferred: keep walking left-right, shoot Creepers; in phase 2 shoot the nearest blob, back off after each teleport |
| Queen Bee (3400 HP) | Larva in Jungle hive, or Abeemination in Jungle | Underground Jungle open cavity or a wide tunnel; bow with piercing arrows; grapple hook; Bezoar or honey for poison | Opens with three horizontal rams, then summons 6/12/18 bees, or fires stingers while hovering/diving; poison; milder enrage outside Underground Jungle | Inferred: run perpendicular to her line during rams, keep jumping stingers, shoot bees first when 12+ appear |
| Skeletron (head 4400 HP, hands 600 each) | Talk to Old Man at Dungeon entrance at night, choose curse | Open flat ground next to the Dungeon (not inside); kill hands first | Hands slash, then head spins and chases for about 6.7 s of each cycle of 13.3 s plus 6.7 s; defence drops to 0 in the spin; at dawn it enrages at 9,999 | Inferred: during hands phase stay under the head and shoot; when the head starts spinning, run horizontally away (it accelerates back), jump when within 3 tiles. Finish before 4:30 AM |
| Deerclops (7000 HP, optional) | Deer Thing in Snow, any time | Flat snowy ground, no platforms; Warmth potion; Hand Warmer; speed boost vs slow | Spike waves toward you (freeze 0.33 s), thrown debris, roar with slow, shadow hands if you stand above it; cloaks if 30+ tiles away | Inferred: stay at 15-25 tiles, step out of the spike line, never stand above it |
| Wall of Flesh (8000 HP) | Guide Voodoo Doll into Underworld lava while the Guide is alive | A bridge of 1000+ blocks; platform bridge: you can drop through and shoot through it, but bottom eye lasers pass; solid bridge blocks lasers but also blocks you; recommended: platforms | Walks toward you, speed grows (8 mph, 9 below 75 percent, 11 below 50, 14 below 25, 17 below 10); lasers worsen as health falls; Hungry get tougher as it loses health (kill first); Tongue if you leave Hell or go behind it | Inferred rule: "run away at its speed with D/A, shoot backwards (cursor behind you), jump over leeches". At 14+ mph you cannot outrun it with plain running; use speed boots or fight earlier, and kill Hungry first |
| The Twins (20,000 Retinazer, 23,000 Spazmatism; phase 2 below 40 percent) | Mechanical Eye (3 lens, 5 iron bars, 6 Soul of Light at Mythril/Orichalcum Anvil), night | Long flat plane; mobility boots; ranged or magic; kill Spazmatism first | Retinazer lasers, 4 charges; Spazmatism flames, 10 quick charges; phase 2: pin-point death lasers (needs line of sight) and a 7 s flame stream | Inferred: keep 20 tiles away, dodge sideways on a charge, jump a flame ball, run in a straight line during the 7 s stream |
| The Destroyer (80,000 HP shared) | Mechanical Worm (5 iron bars, 6 Souls of Night, 6 Rotten Chunks or Vertebrae) at the same anvil, night | Open ground or a platform sky arena; piercing multi-target weapon; no debuff weapons (it is immune) | Leaps from ground, wraps around you, laser barrages (44 damage), 4 percent per segment to release probes (50-damage lasers) | Inferred: watch the minimap for where it surfaces, walk away from the surfacing point, kill probes at range |
| Skeletron Prime (head 28,000; Cannon 7,000; Saw 9,000; Vice 9,000; Laser 6,000) | Mechanical Skull (30 bone, 5 iron bars, 3 Soul of Light, 3 Soul of Night) at same anvil, night | Flat ground or sky bridge; wings; kill arms first, Laser first | Cannon bombs every 2.33 s; Saw stays below; Vice lunges; Laser every 3.33 s; every 10 s the head spins for 6.67 s (damage doubles, defence 48), arms fire faster; enrages at dawn | Inferred: keep moving horizontally; during a spin, run away from the head with jumps at 3 tiles; stay level with the Laser to see it |

Notes
- Eater of Worlds in Corruption worlds and Brain in Crimson worlds; only one is possible per world for the natural spawn.
- All mech bosses are summoned at night and each only once per world to get the first-kill rewards; after one is down, the rest still can be summoned. Hardmode requirement: Wall of Flesh dead, anvil of Mythril/Orichalcum tier (needs new ores).
- Wall of Flesh arena: the wiki states the 1000-block length and platform versus solid tradeoff. It gives no gear list and I did not confirm one beyond the class guide ranking (ranged best).
- Source: https://terraria.wiki.gg/wiki/King_Slime , https://terraria.wiki.gg/wiki/Eye_of_Cthulhu , https://terraria.wiki.gg/wiki/Eater_of_Worlds , https://terraria.wiki.gg/wiki/Brain_of_Cthulhu , https://terraria.wiki.gg/wiki/Queen_Bee , https://terraria.wiki.gg/wiki/Skeletron , https://terraria.wiki.gg/wiki/Deerclops , https://terraria.wiki.gg/wiki/Wall_of_Flesh , https://terraria.wiki.gg/wiki/The_Twins , https://terraria.wiki.gg/wiki/The_Destroyer , https://terraria.wiki.gg/wiki/Skeletron_Prime , https://terraria.wiki.gg/wiki/Mechanical_Eye , https://terraria.wiki.gg/wiki/Mechanical_Worm , https://terraria.wiki.gg/wiki/Mechanical_Skull

## 4. Class, settings, Journey

Ranged main (recommended)
- Why: it works at a distance, so a decision every few seconds is enough; holding left click is one action; the wiki puts ranged
  first against the Wall of Flesh. Inferred: a script can aim by moving the cursor to a boss blob and then hold click.
- Cost: it needs ammo (arrows, bullets), and a gun or bow fires where the cursor points, so aiming needs reading the boss position.

Summoner as the fallback
- Why: minions pick targets themselves; the wiki's Slime Staff page says the baby slime bounces toward enemies on its own.
  Inferred: this removes aiming, and only the dodging is left.
- Pre-Hardmode options from the wiki: Slime Staff 8 damage, Flinx Staff 8, Hornet Staff 12, Imp Staff 17 (Hellstone), Leather Whip 14 (Zoologist, 5 gold), Pygmy Necklace +1 slot, Bee armor +2 slots.
- Weakness: weak damage early, and slots are few at the start (the wiki page does not state the starting number; I believe one, not checked).
- Whips hit in an arc and lose damage per hit in one swing; they need a swing click.

Melee: worst fit. The wiki ranks it last against the Wall of Flesh, and it needs contact with the boss, which is a poor trade with slow reactions (inferred).
Mage: middle; mana management adds another bar to read (inferred).

Difficulty
- Classic is the right start: the user chose it, health loss on hits is lowest of the real modes, a death costs half of carried coins (see knowledge.md).
- Mediumcore and Hardcore: no. Items drop, or the character is deleted.
- Expert and Master: more enemy health and damage, and extra boss attacks. Not good with slow reactions.
- Journey: a Journey character plays only in Journey worlds and the reverse; it cannot be moved to a Classic world. The power menu offers godmode,
  spawn rate 0x to 10x, free time control, duplication, and an enemy-difficulty slider from 0.5x to 3x (1x equals Classic).
  Inferred: a Journey character at 1x is the same fight as Classic but with a safe retry. That fits as a practice world for scripts,
  and for testing boss scripts; but its loot does not move over. The user asked for Classic, so I list it as an option only.

Game settings worth asking the user to set (inferred, all optional; never change them without asking)
- Pause When Unfocused on (existing rule). Auto-pause off: it blocks using inventory items.
- Smart Cursor on (aims at nearby blocks and enemies), if the in-game setting is present in this version; the wiki page was not read. Ask the user to turn it on from Settings > Controls.
- Quick Heal key bound to H (copilot.py already uses it) and quick-buff key; bind a hotkey for each used potion.
- Source: https://terraria.wiki.gg/wiki/Journey_Mode , https://terraria.wiki.gg/wiki/Guide:Class_setups , https://terraria.wiki.gg/wiki/Summoner_class , https://terraria.wiki.gg/wiki/Slime_Staff , https://terraria.wiki.gg/wiki/Death

## 5. First-session checklist (10 steps)
1. User creates a Classic character and a Classic world (small world, default seed). Claude checks nothing is on "Journey".
2. Settings: Pause When Unfocused on, window 16:9; Quick Heal key H. Run `python terraria\copilot.py --no-mic` with `read_check.py` to confirm the screen reads.
3. Calibrate `vitals.py`: read hearts at 100 health (5 hearts at 20 health each? Check in game: new characters show 5 hearts if each is 20). Fix the heart scale in `View.hearts()`.
4. Build `hotbar.py` and print the selected slot while the user presses 1-5.
5. Day 1 by talk: wood, bench, house, door; Claude picks next target, user confirms; script `chop.py` is tried only on one tree.
6. Dig a safe shaft with `mine.py` for 2 minutes; stop on any damage; confirm the lava stop rule with a lit screenshot.
7. Find the first Life Crystals and chests together; Claude reads each tooltip aloud before using it.
8. Anvil, iron armor, ranged weapon; Claude equips by left-click drag and checks the tooltip in a screenshot.
9. Night one: stay in the house or tunnel; practise `survive.py` on a night enemy at the door, with the user watching.
10. End of session: write a short note (what worked, hearts reading, heart count) into knowledge.md or a new log. Ask first.
- Source: knowledge.md, copilot.py, https://terraria.wiki.gg/wiki/Guide:Walkthrough

## 6. Not confirmed
- Starting health 100 and heart count of 5 at start, minion slot count at start, fall damage threshold, Smart Cursor details, armor tiers by name, and whether early minions need manual aim: not verified on wiki pages read.
- Skeletron's recommended arena, the Wall of Flesh gear list, and the Guide:strategies pages were not fetched; those wiki pages point to them.
- Mechanical boss recipes are from the item pages; the Destroyer recipe shows two alternates.
- All "inferred" movement rules above are untested in play.
