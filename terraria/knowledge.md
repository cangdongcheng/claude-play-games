# Terraria knowledge sheet (PC 1.4.4+, wiki: terraria.wiki.gg)

Written for Claude (slow decisions, scripts do reflexes). Numbers are Classic/Expert/Master where three are given.
Wiki says current desktop is about 1.4.6.x; several pages note their source-code data comes from 1.4.4.9-1.4.5.8 and may be dated.
"inferred" = my reading, not stated by the wiki. Difficulty of this world is unknown: check before trusting any Expert/Master number.

## 1. Events

### Overlap rules (summary)
- Only ONE invasion at a time (Goblin Army, Frost Legion, Pirate, Martian Madness). Starting another fails; items are not used up.
- Old One's Army also blocks natural invasions.
- Pumpkin/Frost Moon do not stack with Blood Moon (you just get the Pumpkin/Frost Moon). Summoning a Pirate Invasion during either one cancels it.
- Lunar Events block natural Blood Moon, Goblin Army, Pirate Invasion, Solar Eclipse. Slime Rain still can happen.
- Pirate/Goblin invasions do NOT block Blood Moon, Eclipse or night bosses; invasion enemies just replace normal (non-boss) spawns.
- Solar Eclipse can follow or precede a Blood Moon, and invasions can run during it.
- Martian Probe will not appear during: any boss, Goblin Army, Frost Legion, Pirate, Martian Madness, Lunar Events, Old One's Army, Pumpkin Moon, Frost Moon.
- Invasions (Goblin, Pirate, Martian) are not ended by dying or quitting; progress is saved.
- Town NPC spawn-rate calming is switched off during all of these (see section 3).

### Martian Madness
- Trigger: a Martian Probe must detect a player and then ESCAPE. No item summons it. Needs Hardmode after Golem, no other invasion, a player with 200+ max HP. Killing the probe (minions' contact damage can do it) prevents the event.
- Probe: 500/1000/1500 HP, contact damage only (5/10/15). Starts with a green light; turns red when its light scan hits you directly, then it flies off, passing through blocks. Attacking it does not make it notice you. If you chase it up, it vanishes before the top and the event still starts.
- Probe spawns above ground in the outer two thirds of the world, mostly Space; never near world centre; most background walls block its spawn (glass, cloud, fence, confetti, echo walls do not). Water Candle raises the chance (a Water Candle in Space still spawns it reliably). Blood Moon/Eclipse raise chance. Chance falls a lot after the first completion. Lifeform Analyzer shows it.
- Enemies: spawn only if you are no deeper than 67.5 tiles under the surface AND within 187.5 tiles horizontally of the world spawn point. Then they override normal spawns completely. Exception: if the invasion sits within 5 tiles of world centre, being within 187.5 tiles of any town NPC also counts, but then only about 2/3 of spawns are overridden. Enemies start at the spawn point immediately (no walk-in from the edge).
- Escape/avoid (from the above, inferred use): go deeper than 67.5 tiles or farther than 187.5 tiles from spawn and from town NPCs to stop new spawns.
- Mix: Walker ~14%, Officer/Gray Grunt/Gigazapper ~14% each, Ray Gunner and Brain Scrambler ~11% each, Drone 5.6%, Scutlix and Engineer 6.6% each, Saucer 2.9% (only once progress is 30%+, one at a time, Walker one at a time).
- Ends: kills needed = 160 + 40 x players (200 solo). Saucer counts 10, Tesla Turret 0, rest 1. Defeating a Saucer gives 5% (single-player). Message: "The martians have been defeated!"
- Worth getting: Saucer drops (Xeno Staff, Influx Waver, Laser Machinegun, Electrosphere Launcher, Xenopopper, Cosmic Car Key = UFO-style mount, Arc Surge 2%, 16.7% each for the six main ones; Master: Cosmic Skateboard 25%). Common enemies drop Laser Drill, Anti-Gravity Hook, Charged Blaster Cannon at 1/800 (1.4.0.1+). Martian Conduit Plating (building). Cyborg and dyes unlock. Expert does not raise drop rates.
- Farming tip from wiki: two portals/teleporters ~500 tiles apart despawn regular invaders without adding progress, giving Saucers more tries once at 30%+.
- Sources: https://terraria.wiki.gg/wiki/Martian_Madness , https://terraria.wiki.gg/wiki/Martian_Probe

- Arc Surge: magic weapon, 180 damage, only from Martian Saucers at 2%, in every mode, since version 1.4.5.7 (checked
  2026-12-16 on terraria.wiki.gg/wiki/Arc_Surge; this game is 1.4.6.2 and contains it). One saucer at a time, from 30%
  progress on. Each drops exactly one of the six main items, so counting those counts saucers: about 3 or 4 per invasion.

### Pirate Invasion
- Trigger: Pirate Map (needs a 200+ max HP player), or random at dawn in Hardmode (about 3.3% first time, 1.6% later; needs an Altar destroyed).
- Enters from left or right world edge, walks toward spawn; spawns only near the invasion front (or near town NPCs once at centre). Same depth/distance rule as above (67.5 down, 187.5 sideways).
- Ends at 120 + 60 x players kills (180 solo). Captain = 5, Flying Dutchman = 10. Dutchman needs a 40x30 open area and progress over 50%.
- Worth getting: Coin Gun, Cutlass, Pirate Staff, Discount Card, Gold Ring, Lucky Coin, Barrel Launcher, The Dutchman (Flying Dutchman drop; I did not check what it is). Gold from Flask of Gold. Pirate Maps drop at the Ocean.
- Source: https://terraria.wiki.gg/wiki/Pirate_Invasion

### Goblin Army
- Trigger: Goblin Battle Standard, or dawn roll (1/3 if never beaten, 1/30 pre-Hardmode after, 1/60 Hardmode after). Needs a Shadow Orb/Crimson Heart broken, 200+ max HP player.
- Enters from a world edge toward spawn; same area rule. Ends at 80 + 40 x players kills (120 solo). Warlock = 10.
- Endgame value low: Hardmode Warlock drops Shadowflame Hex Doll/Knife/Bow. Spiky Balls, Harpoon. Not worth a detour; first clear unlocks Goblin Tinkerer (done already).
- Source: https://terraria.wiki.gg/wiki/Goblin_Army

### Solar Eclipse
- Trigger: 1/20 each dawn after a mechanical boss, or Solar Tablet. Lasts the whole day (4:30 AM to 7:30 PM). Surface only: going underground avoids it. Cannot skip it by sleeping; Enchanted Sundial can.
- After Plantera: Mothron, Baby Mothron, Butcher, Deadly Sphere, Dr. Man Fly, Nailhead, Psycho. Reaper after all mechs. Spawn rates are very high.
- Deadly Sphere: 100/200/300 damage, 350/700/1050 HP, defense 80, charges repeatedly once it notices you; cannot charge through blocks. Lifesteal may fail on it (defense). Drops Deadly Sphere Staff (3.3%, 6.6% Expert) - already owned.
- Worth getting: Death Sickle, Broken Hero Sword (for Terra Blade; owned), Butcher's Chainsaw, Eye Spring, Moon Stone, Nail Gun, Psycho Knife, Neptune's Shell, Midnight Sun; Mothron Wings. Cyborg then sells Rocket IV/Cluster Rocket II.
- Source: https://terraria.wiki.gg/wiki/Solar_Eclipse , https://terraria.wiki.gg/wiki/Deadly_Sphere

### Blood Moon
- Trigger: 1/9 per night (1/6 in Celebration Mk10 and Zenith seed worlds), or Bloody Tear at night. Not on a new moon; no player over 120 HP means no event. Lasts 7:30 PM to 4:30 AM, surface only.
- Surface spawn rates up, zombies open doors, enemies near towns, extra coin drops. Stacks with Water Candle and Battle Potion.
- Hardmode fishing: Hemogoblin Shark, Blood Eel, Dreadnautilus. Fishing during it can also catch the Surly Slime pet. Drops: Sanguine Staff, Blood Moon Monolith, Blood Thorn, Haemorrhaxe, Drippler Crippler, Chum Caster, Shark Tooth Necklace, KO Cannon. Probably low value for this character, but fine for coins.
- Source: https://terraria.wiki.gg/wiki/Blood_Moon

### Pumpkin Moon
- Trigger: Pumpkin Moon Medallion at night. 20 waves. Ends at 4:30 AM no matter what; goal is wave 20 before dawn (wave 15 gives a Halloween day).
- Points to wave 15: 3,410; wave 20: 10,160 (points x2 Expert, x2.5 Master).
- Dying does NOT cancel it (you respawn). In single-player, leaving and re-entering the world cancels it. Mechanical bosses cannot spawn naturally during it.
- Danger: Mourning Wood (passes through blocks), Pumpking (flies through blocks), Headless Horseman; several boss-grade enemies at once in late waves.
- Water/Peace Candles and Battle/Calming Potions have NO effect.
- Worth getting: The Horseman's Blade, Raven Staff, Bat Scepter, Candy Corn Rifle, Jack O' Lantern Launcher, Stake Launcher, Spooky Hook, Black Fairy Dust, Dark Harvest. Trophies guaranteed from final wave. Rare drops are rare, expect repeats.
- Source: https://terraria.wiki.gg/wiki/Pumpkin_Moon

### Frost Moon
- Same structure as Pumpkin Moon (Naughty Present, 20 waves, same point totals, ends 4:30 AM, Christmas day at wave 15, dying does not cancel it). Candles/potions have no effect; wiki recommends Warmth Potion (less damage taken).
- Bosses: Everscream, Santa-NK1, Ice Queen (wave 19 caps 7/5/4; no cap at wave 20). Also Krampus, Yeti, Elf Copter, Present Mimic.
- Worth getting: Christmas Tree Sword, Razorpine, Festive Wings, Christmas Hook, Chain Gun, Elf Melter, Blizzard Staff, North Pole, Snowman Cannon.
- Source: https://terraria.wiki.gg/wiki/Frost_Moon

### Old One's Army
- Trigger: Eternia Crystal on an Eternia Crystal Stand (Tavernkeep sells both; he needs a boss kill to appear). Needs a flat clearing at least 60 tiles each side of the stand and 10 tiles tall.
- Enemies come from portals up to 120 tiles away on both sides, start ghostly and pass through walls. Crystal is the objective: destroyed crystal = loss. Tier 3 (after Golem): 7 waves ending in Betsy. Wave timer 30 s; the stand's activate key skips the wait.
- Rewards: Defender Medals (Tier 3: 100 total), Tavernkeep sentries/gear. Teleporters do not affect enemies but players may use them. Pylon rules for it: see section 3.
- Source: https://terraria.wiki.gg/wiki/Old_One%27s_Army

### Lunar Events
- Trigger: defeat the Lunatic Cultist. Four pillars (Solar, Vortex, Nebula, Stardust) get shielded; 100 kills of that section's enemies (50 after first Moon Lord kill) drops the shield. When all four are down, "Impending doom approaches..." and Moon Lord spawns after one minute.
- Sleeping disabled. In single-player pillars persist after death/quitting until destroyed. Quitting after the doom message cancels the Moon Lord. Celestial Sigil does not work while a pillar stands.
- Pillar fragments for gear; Moon Lord loot (Meowmere, Terrarian etc.).
- Source: https://terraria.wiki.gg/wiki/Lunar_Events

## 2. Dangers for this character (500 HP)

| Threat | Number | Avoid |
|---|---|---|
| Martian Saucer Deathray | 100/200/300 (core phase: 160/320/480); lasts ~4 s, in Expert/Master phase 2 passes through blocks | Get above the saucer (wings/mount), or move the same way it moves; dash with perfect timing; on phase change run far away |
| Saucer missiles | 100/148/222 each, 7 homing | Run away while it fires so they hit ground ahead |
| Saucer lasers | 70/120/180, ~2.5 s volley at your previous position | Stay above/below the beams |
| Saucer scraps (dropped from broken turrets) | 60/100/150 on touch | Do not land on them |
| Saucer contact | 50/100/150; turrets 60/120/180 | Keep distance |
| Deadly Sphere | 100/200/300 contact, defense 80 | Kill from range; block its path |
| Torch God | 40/80/120 per flame x up to 200 | Only start deliberately (section 4) |
| Empress of Light (daytime) | lethal "enraged" hits; dodge/damage-reduction fails vs contact/dash | See section 4 |
| Moon Lord Phantasmal Deathray | passes through blocks if head line-of-sight blocked | Kill the head eye first (stops deathray and leeches) |

- Inferred: with 500 HP one Deathray (max 300, or 480 from the exposed core in Master) is survivable before defense, but chained hits (ray + missiles + lasers) are the killer. Keep HP high and heal early; the wiki gives no HP threshold.
- Saucer is only fought in Martian Madness; 17,000/45,900/68,850 HP, defense 100.
- Source: https://terraria.wiki.gg/wiki/Martian_Saucer , https://terraria.wiki.gg/wiki/Deadly_Sphere , https://terraria.wiki.gg/wiki/Torch_God

## 3. Useful facts for a slow player

### Spawn-rate changers (multiplicative; same item does not stack with itself)
| Item | Spawn speed | Max enemies |
|---|---|---|
| Battle Potion | x2 | x2 |
| Calming Potion | -39% | -40% |
| Water Candle (held counts) | +33% | +50% |
| Peace Candle (held counts) | -23% | -30% |
- Water + Peace Candle cancel each other (except the Space case: Water Candle in Space gives +168% rate).
- Pumpkin/Frost Moon: these have no effect (wiki). Other events: the wiki does not say clearly; treat as unconfirmed.
- Town NPCs lower spawns (1 NPC = half, 2 = third, 3+ = none in Classic), but not during invasions, Blood Moon, Eclipse, Pumpkin/Frost Moon, Old One's Army, or in Corruption/Crimson.
- Source: https://terraria.wiki.gg/wiki/Spawn_rate

### Pausing in single-player (desktop)
- Opening the Esc settings menu pauses the game always.
- Autopause (default OFF) also pauses on inventory, signs, announcement boxes; with it ON you cannot use or place items from the inventory.
- "Pause When Unfocused" (default OFF, single-player only) pauses when you Alt-Tab.
- The wiki has no page named Pause; this is from the Settings page.
- Source: https://terraria.wiki.gg/wiki/Settings

### Pylons
- Both the pylon you stand near and the target need 2+ housed NPCs (home tiles within a 169x124 rectangle centred on each pylon, NPC under 100 tiles from home). Biome pylons must sit in their biome. You must be within about 61x62 tiles of the pylon. Minimap must be on. One of each type per world.
- Since 1.4.5.0 pylons work during non-event bosses, Martian Probe, Frost Moon, Pumpkin Moon, Old One's Army and invasions (1.4.1 allowed Lunar Events, 1.4.4 the Moon Lord summon).
- Still blocked by unsafe Lihzahrd walls pre-Plantera. The wiki states no rule about nearby enemies blocking use.
- Universal Pylon: works anywhere without NPCs; Zoologist sells it at a full Bestiary.
- Source: https://terraria.wiki.gg/wiki/Pylons

### Shellphone
- Base item cycles four destinations: world spawn, Ocean, Underworld, bed spawn ("Home"). Right-click toggles destination (right-click does not work for Claude: expect to use the variant currently set, or have the user change it).
- Variants: Home (5358), Spawn (5359), Ocean (5360), Underworld (5361). Wiki lists no cooldown. Introduced 1.4.4.
- Source: https://terraria.wiki.gg/wiki/Shellphone

### Death penalty
- Classic (softcore): lose half of carried coins in Classic world, three quarters Expert, all Master. Items kept. Respawn 10 s (Classic), 15 s (Expert); longer if a boss is within 250 tiles in multiplayer.
- Mediumcore: drops all carried items (incl. coins, ammo); can be picked back up.
- Hardcore: drops everything and the character is deleted.
- Journey: not described on the page.
- Respawn at half health (or 100 if lower). Frost/Pumpkin Moon and Old One's Army stop the quick-respawn skip.
- Source: https://terraria.wiki.gg/wiki/Death

## 4. Ideas to do together
- Empress of Light in daytime: kill a Prismatic Lacewing (Hallow surface, dusk to midnight, after Plantera; catch it with a net and keep it) then fight between 4:30 AM and 7:19 PM. All damage in daytime gives Terraprisma. Her day attacks are lethal and dodge effects fail, so do not rely on defence, campfire or heart lantern; rely on mobility and range. In Remix/Zenith worlds she is enraged whenever above the surface layer.
- Torch God: place 101+ torches within a 41x41 area underground and stand in it; 200 flames, 3/s, plus Blackout. Needs 95+ fired for the Torch God's Favor (achievement). 60 s cooldown after. Fun but risky.
- Moon Lord: scripted tournament; Zenith wiki claims it can kill Master Moon Lord in about 11 s (optimized builds only).
- Martian Madness: wait for a probe, then fight the invasion for the Cosmic Car Key and Xeno Staff etc. (probe is rare after the first completion; Water Candle in Space helps).
- Secret seeds in a new world: e.g. "hocus pocus" (permanent Halloween), "jingle all the way", "planetoids", "waterpark", "truck stop", "beam me up", "too easy" (Hardmode start), "night of the living dead", "what a horrible night to have a curse" (play as Vampire). The wiki page lists 38; it did not list Drunk, Zenith, Celebration, Not the Bees, Remix etc.
- Fishing quests: one per day at 4:30 AM, rewards at set counts (10th Angler Hat ... 30th Golden Fishing Rod, 25th Bottomless Water Bucket). Achievements at 1/10/25/50/200 quests. Love Potion improves reward odds.
- Bestiary: 546 entries; Zoologist sells more as it fills; 100% unlocks the Universal Pylon at the Zoologist. Needs player-made evil biome, Halloween and Christmas events, statue spawns for rare enemies. Kills of a banner type: 1/10/25/50 unlock stages.
- Pumpkin/Frost Moon runs for weapons and Spooky Hook / Christmas Hook.
- Sources: https://terraria.wiki.gg/wiki/Empress_of_Light , https://terraria.wiki.gg/wiki/Torch_God , https://terraria.wiki.gg/wiki/Secret_world_seeds , https://terraria.wiki.gg/wiki/Angler , https://terraria.wiki.gg/wiki/Bestiary

## 5. Trivia
1. Zenith has the most complex crafting tree in the game: 22 base items; the swords it throws include ones not in its recipe (e.g. Terragrim). (Zenith)
2. Zenith swords move in sharp angles if you teleport or use a portal while swinging. (Zenith)
3. Zenith can be shimmered into the True Copper Shortsword. (Zenith)
4. Moon Lord can't be attacked by town NPCs; he drops more coins than any other boss or enemy. (Moon Lord)
5. Moon Lord was originally planned as the actual Moon falling on the world. (Moon Lord)
6. A Journey Mode player can change Moon Lord loot by moving the difficulty slider during his death animation. (Moon Lord)
7. The Merchant sells Furnaces in the Jungle because the Not the Bees seed has no stone. (Merchant)
8. The Guide Voodoo Doll exists as revenge on the Guide for always opening the door; killing a Guide named Andrew drops a Green Cap. (Guide)
9. The Deadly Sphere references the Sentinels from the film Phantasm and has the third highest defense of any ordinary enemy (80). (Deadly Sphere)
10. A Martian Probe that escapes does not unlock its Bestiary entry; killing it 10 times does. (Martian Probe)
11. A fishing pond only needs to be 1 tile wide (75 deep). Fishing in Shimmer is impossible. (Fishing)
12. Martian Madness enemies spawn at the world spawn point at once, unlike other invasions that walk in from the edges. (Martian Madness)
- Sources: https://terraria.wiki.gg/wiki/Zenith , https://terraria.wiki.gg/wiki/Moon_Lord , https://terraria.wiki.gg/wiki/Merchant , https://terraria.wiki.gg/wiki/Guide , https://terraria.wiki.gg/wiki/Deadly_Sphere , https://terraria.wiki.gg/wiki/Martian_Probe , https://terraria.wiki.gg/wiki/Fishing

## Not confirmed on the wiki pages read
- Whether Water/Peace Candles and Battle/Calming Potions change Martian Madness, Pirate, Goblin and Eclipse spawns (page vague).
- What "The Dutchman" drop is; Frost Legion and Slime Rain not covered.
- Journey-mode death penalty; Shellphone cooldown (none listed).
- Secret seed names Drunk, Zenith, Celebration, Not the Bees, For the Worthy, Remix: effect not on the seeds page read.
- **Look at the map after every trip (16 Dec, 20:04).** I ran past two Life Crystals at 20 tiles because I only watched the cave. The minimap shows everything my light ever touched, one pixel a tile; a Life Crystal is 2 x 2 pixels of (174, 24, 69), darker in the dark, down to (11, 1, 4). `compass.py` reads it.
- **A straight shaft from the surface beats a long cave way with lakes** when the target's place is known: about 0.4 to 0.6 tiles a second, no swimming, no fights. Put a stone lid over your head: eyes fall down the chimney.
- Digging two tiles wide: aim at both columns by turns, or one column goes down and I stand on the other for a minute.
- **Diving:** one breath is 23 s. Know the exact spot before going down, carry a light (a torch on the wall above the water, glowsticks under it), work near the surface. The guard presses jump at 5 bubbles, which helps only near the surface; at 3 the mirror takes me home.
- **One script for the legs at a time.** A forgotten background walk and a new one pulled me 60 tiles the wrong way.
- Last tiles before a hole: `D0.45` moves only about one tile, `D0.6` two.

## Where to go on (16 Dec 2026, 22:05)
- Reflection and the plan for the next stream: `docs/reflection_2026-12-16.md`. Below are older notes; where they differ, these lines count.
- 19 deaths, 4 of 6 lenses, bed set at home again, shaft 1 has a stone lid, nurse in town. I stand on the arena line above the ruins.
- Arena: one straight platform from the roof of home (2 above it) to 20 tiles past Frank's house, 86 tiles. Way up: out of the left door
  onto the bank, jump, jump. About 140 platforms left in slot 9; second floor 7 tiles higher if wanted. Axe is in row 2, column 3.

- Claude: 9 hearts (180 life), 18 deaths, defence 4. The mirror now leads to the merchant's house (world spawn): `todepth.sh` dug up the bedroom floor at home, the bed must be set again.
- Shaft 1 is 10 tiles left of the merchant's door, 80 tiles straight into a pond (no damage). Its cave: ledge on the right -> tunnel -> shaft 2 -> heart rooms; hill on the left -> shaft 3 -> purple hall (torch beside a silver rock).
- Not yet seen: a big brown cave up left of the purple hall, a cave 40 tiles to its lower left, a purple room to the lower right, and things on the floor of the pond under the merchant's house (a square one may be a chest).

## 17 December, evening stream
- Arrows: 2 planks -> 1 Wood -> 25 Wooden Arrows at the workbench (next to the bed; pine wood does not count). 10 of them + 1 fallen star -> 10 Jester's Arrows (anvil). Standing on the workbench both are in reach. The open bag stops the clock.
- Crafting by click needs a held button: `@35,489:2.6` made 13 times 2 planks -> 1 Wood. Click another recipe once and it moves to (35,489).
- `patrol L R` counts from where the runner starts, not from my bed. The meadow with torches: from home `patrol 92 130`.
- A night of hunting eats about 300 arrows. One eye in three drops a lens.
- Presents from zombies in costume: tree blocks, candy cane blocks, and once the Candy Cane Hook (now equipped; the sapphire hook is in the bag).
- Rope: the first second of S is slow (2 tiles in 0.6 s), then about 17 tiles a second. D on a rope first swings to its other side, a second D steps off.
- A thing that will not jump into the bag: the bag is full.
