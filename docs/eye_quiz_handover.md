> Out of date since the subtraction of 20 Dec 2026: its tools table names retired scripts; the one live path is `terraria/core/live.py` (see `terraria/core/LIVE.md`).

# Eye of Cthulhu quiz: handover for the Opus pilot (written 20 Dec 2026)

You play the user's Terraria (1.4.4+, Classic, singleplayer) through screenshots in, keys and mouse out. Goal: kill the Eye of
Cthulhu within about 5 h of play. Three quizzes and two live tests failed on basics (slimes, walking, falling in my own shaft;
`terraria/deaths.md` 62-69). Your hands are weak: fast, precise control is unreliable; slow menu work (crafting, chests, placing,
NPCs) works at 10-15 s a step. This plan spends as little fast control as possible.

## 0. Read this first: what the fight model changed (added at the end of the night)

After this plan was written, the fight was simulated (`terraria/core/eye_results.md`, 100 fights a cell, kill speed checked against
the user's own fight on film; the Eye's dash timings are guesses, and damage taken is known only within a factor of 2). It overrules
sections 2, 4 and 5 where they disagree:

- **Standing still loses every fight.** Do not stand at the campfire. Keep running along the arena, turn at its ends, and jump when
  the Eye dashes at you. The arena must be long: 80+ flat tiles, a campfire near each end and the middle.
- **Life and defence decide it, more than the bow.** Win rate with an Iron Bow + Flaming Arrows and 5 Lesser Healing Potions, if the
  pilot dodges as well as the user (a clumsy pilot does about half as well or worse):

  | max life | defence 0 | defence 5 | defence 9 |
  |---|---|---|---|
  | 100 | 32% | 56% | 78% |
  | 200 | 79% | 96% | 99% |

  So at 100 life the cheap lever is defence: Wood armour (3) + an **Ironskin Potion** (+8, lasts minutes: drink just before the
  summon) = 11. Recipe from memory, UNVERIFIED, read the tooltip: Bottled Water + Daybloom + 1 iron or lead ore at a placed Bottle.
  Daybloom is the yellow flower on surface grass; Bottle = Glass at a Furnace, Glass = Sand at a Furnace; fill bottles standing at water.
  Every Life Crystal passed is worth taking (+20 life): 5 of them turn 56% into 96%.
- **Flaming Arrows are not optional**: wooden arrows do 3 a shot against the Eye's phase-1 defence and never win.
- **Aim and lag**: an aim error of 2 tiles costs 10-20 points, 4 tiles about 45; a loop slower than 0.4 s a look costs 30-40.
  The aim loop (C7) matters as much as the gear. `terraria/core/eye_film.py find_eye(frame)` finds the Eye in 80% of the user's film
  frames (it expects a 1280x720 picture: resize the live grab first); the boss bar at the bottom middle is the most reliable sign of
  the fight's progress, and its icon changes from an eye to a mouth at phase 2.
- **Heal at 35% of life**, not 50%.
- **The minecart is worse, not better** (in the model): drop it.
- Honest odds of the fight itself once reached with Iron/Lead Bow, Flaming Arrows, 100 life, defence 11, 5 potions: perhaps 30-50%.

## 1. Goal and stop rules

- Goal: "Eye of Cthulhu has been defeated!" in the chat, in the world and character the user names. Nothing else counts.
- Play only in the quiz world/character the user names. Ask the user before anything that could touch their main world or
  characters (opening another world, moving items between characters, changing settings or key bindings).
- Before every live run write four lines (purpose, one measure, success, stop rule) and start the recorder (section 6).
- Stop and ask the user: on any sign you are in the wrong world/character; before changing any game setting; if a step's time
  budget is spent twice over; if two deaths come within 10 minutes (the loop that killed deaths 59-61 and 68-69).
- Never tell the user something happened (killed, saved, crafted) before you have seen it on the screen. A sudden jump to full
  life is a respawn, not a reader fault.

## 2. Deciding conditions (re-read before each step and at every dusk)

The user's own kill (docs/player_eye_run_2026-12-19.md, 2 h 11 min, no deaths) was decided by four states: 15+ hearts, a bow,
good arrows, a platform arena. You will not reach 15 hearts. The plan replaces hearts with DPS, regen and potions.

| # | Condition | Target (minimum) | How to measure on screen |
|---|---|---|---|
| C1 | Bow | Iron or Lead Bow (fallback Copper/Tin; Wooden only if nothing else) | hover the bar slot, read the tooltip name |
| C2 | Arrows | 400+ in the ammo slots, 150+ of them Flaming | bag open (I), ammo column right of the bag; hover for count |
| C3 | Summon | 1 Suspicious Looking Eye (2 is better: a death costs one) | bag, tooltip |
| C4 | Life budget | 4+ healing potions (Lesser 50 / Healing 100), max life 100+ | bag; hearts top right (5 hearts = 100) |
| C5 | Defense | 11 = Wood armour (3) + Ironskin Potion (+8), see section 0; 3 is not enough | bag open: the shield number beside the armour slots |
| C6 | Arena | flat open ground 80+ tiles long, 2-3 campfires along it, torches every ~8 tiles, no trees, no water | a screenshot at dusk |
| C7 | Aim loop | a script that points at the biggest moving flying thing and fires; tested on 5+ Demon Eyes, 40%+ of arrows hit | its log: arrows fired vs hits/kills |
| C8 | Time | summon at dusk (sky turning dark), at full life, inside the campfire's buff (icon top left) | screenshot |

Go when C1, C2 (at least 300 arrows), C3, C4 (3+ potions), C6, C7 hold. Do not wait for the full wish list (the user: readiness is
re-judged, the fight starts when it is enough).

## 3. Wiki facts the plan rests on (terraria.wiki.gg, checked 20 Dec; UNVERIFIED = not confirmed)

- Eye, Classic: 2800 life. Phase 1 (above 1400): damage 15, defense 12, summons 3-4 Servants (8 life, 12 damage) then 3 charges,
  repeats. Phase 2 (below 1400): damage 23, defense 0, 3 rams then a pause, no Servants. It flies through blocks in both phases:
  walls, pockets and tunnels do not protect from it. Dash speeds: UNVERIFIED.
- Despawn: at dawn (4:30 AM), if you die, or if it is too far off-screen. So a fight must finish within one night (about 9 real min
  from 7:30 PM). Death in the fight = the summon is lost.
- Natural spawn needs 200 max life, 11+ defense and 4 town NPCs: it will NOT come to you at 100 life. You must summon it.
- Suspicious Looking Eye: 6 Lens at a Demon or Crimson Altar; usable at night only. Also 1 in 5 Gold/Ivy chests in the caverns
  (too deep for us). Altars are "mainly in and around chasms" of the Corruption or Crimson; a few elsewhere underground, maybe none.
- Lens: Demon Eye drop 33% (Demon Eye: 60 life, 18 damage, 2 defense; it bounces off blocks, does not pass them). 6 Lens = about
  18 Demon Eye kills; 12 Lens for two summons.
- Defense in Classic: damage taken = hit - defense/2 (minimum 1). So arrows lose 6 against phase 1, nothing in phase 2.
- Bows (damage / use time / recipe): Wooden 4/30/10 wood at Work Bench; Copper 6/29, Tin 7/28, Iron 8/28, Lead 9/27, each 7 bars
  at an anvil. Arrow damage adds to the bow's. Wooden Arrow 5 (Wood + Stone at Work Bench -> 25; amounts per craft UNVERIFIED, read
  the crafting tooltip). Flaming Arrow 7, 33% to set On Fire (10 Wooden Arrows + 1 Torch -> 10, by hand). Torch: Gel + Wood -> 3.
- Stations: Work Bench 10 wood. Furnace 20 Stone + 4 Wood + 3 Torches at a Work Bench. Iron/Lead Anvil 5 bars at a Work Bench.
  A bar is 3 ore at a Furnace (UNVERIFIED in this pass; standard). Wood Platform: 1 wood -> 2.
- Life: Lesser Healing Potion heals 50 (Mushroom + 2 Gel + 2 Bottles at a placed Bottle -> 2); Healing Potion 100; potion sickness
  60 s for both. Bottle: Glass at a Furnace -> 2; Glass from Sand at a Furnace. Pots underground often drop Lesser Healing Potions.
  Campfire (10 Wood + 5 Torches): +0.5 life/s nearby. Heart Lantern needs a Life Crystal (skip). Ironskin +8 defense (needs
  Daybloom + Bottled Water + ore; only if you happen to have them). Life Crystal +20 max life each.
- Armour: Wood 75 wood, 3 defense total. Iron 60 bars (9), Lead 60 bars (11): too much ore for us; take a helmet only if ore is spare.
- Minecart: free Wooden Minecart (mount key near a track); track = 1 bar + 1 wood -> 50 at an anvil (amounts UNVERIFIED);
  bumper = hammer the last track tile; top speed 37.5 tiles/s; weapons usable while riding; whether the Eye still hurts a rider:
  UNVERIFIED (assume yes).
- Swords hitting through blocks: UNVERIFIED (I believe broadswords do; test it once by day on a slime through one dirt block).
- Bow fire while holding the mouse: depends on the Settings "Autofire" option (wiki/Autoswing); do NOT change it without the user.
  Your aim loop must click once per shot (about every 0.45 s) unless the user turns Autofire on.

### Time to kill (my arithmetic, 50% of arrows hitting, ignores fire damage and crits)

| Setup | Hit P1 / P2 | Shots/s | Phase 1 | Phase 2 | Total |
|---|---|---|---|---|---|
| Wooden Bow + Wooden Arrows | 3 / 9 | 2.0 | 7.8 min | 2.6 min | 10.4 min: longer than a night. NO |
| Wooden Bow + Flaming | 5 / 11 | 2.0 | 4.7 min | 2.1 min | 6.8 min: marginal |
| Copper Bow + Flaming | 7 / 13 | 2.07 | 3.2 min | 1.7 min | 4.9 min |
| Iron Bow + Wooden Arrows | 7 / 13 | 2.14 | 3.1 min | 1.7 min | 4.8 min |
| Lead Bow + Flaming | 10 / 16 | 2.22 | 2.1 min | 1.3 min | 3.4 min (40% hit: 4.3 min) |
| Shuriken (10, 15 use time) | 4 / 10 | 4.0 | 2.9 min | 1.2 min | 4.1 min, but needs the Merchant and money: no |

Shots needed at 50%: about 450 (Lead + Flaming). Hence C2: 400+ arrows. A 9-minute night leaves room for one ore bow; the
Wooden Bow fails on time alone.

### Your candidate low-control ideas, judged

- a. Minecart shuttle: cheap in bars (8 bars = 400 track) but new mechanics (mount key, hammering bumpers, placing 200+ track in a
  straight line), contact damage to the rider unknown, and every reversal at a bumper is a slow moment the Eye can hit. NOT for this
  quiz. Only if C1-C7 are done with 1.5 h to spare, try it once by day.
- b. Lens from a sealed pocket at night: yes, this is the plan's lens source and uses "dig in", which the user praised. It needs the
  sword-through-block test first (UNVERIFIED). If swords do not hit through, use the same pocket with a 2-tile window in the roof
  only after the aim loop works (C7). Lenses fall on the roof; collect them at dawn by mining the roof (items stay).
- c. Weapon: Lead/Iron Bow + Flaming Arrows. Copper/Tin Bow is the fallback (copper is the commonest ore near the surface).
- d. Life: no crystal hunting as a goal (0 found live in 5 days). Take any you pass. Potions from pots, plus a campfire.
- e. Other easy strategies: the wiki's guide uses a one-screen arena of platform rows 6+ tiles apart (needs jumping between rows:
  too much control for us), a long skybridge to run along (same), or a minecart loop (see a). A flat cleared field with a campfire
  and torches is the low-control version; use it.

## 4. The route (budget 3 h 50 min of play; 1 h spare). Real time: a day is 15 min, a night 9 min

The game starts at 7:30 AM. Rule over all steps: when the sky starts to darken, stop the step and go to the night step.

**Step 0. Setup (10 min).** Purpose: right world, recorder on, bar known. Do: confirm world and character names with the user;
game on the upper screen; start `terraria/core/film_me.py 300` and `terraria/deathwatch.py 300`; `limbs/hotbar.py` to read the bar;
open the full map once (M, held 0.12 s) to see spawn surroundings. Worked: film file growing, bar printed. Fail: ask the user.

**Step 1. Wood and gel, day 1 (15 min).** Purpose: 200 wood, 15+ gel. Do: `limbs/day.py chop 45 a|d` repeatedly (live: 24 wood in
20 s, kills slimes); between runs read life. Worked: wood count in the bag. Fail (blocked by a placed object, no tree in 5 s):
walk 20 tiles the other way and run it again; never chop by aiming yourself (death 62).
Craft (bag with I, `bag.py` / `craft.py`, only with no enemy in sight): Work Bench, torches (keep 30), Wood armour (equip:
defense 3), 2 stacks of platforms only if wood is spare.

**Step 2. Night 1: dig in, test, lens (9 min).** Purpose: survive, learn if swords hit through blocks, first lenses. Do at the
first dusk sign, 20+ tiles from spawn and from any tombstone, with nothing in sight: `limbs/day.py hide 540` (6 rows down, wood
roof). Look round first (death 66). Inside: torch placed, crafting is safe here (menus with nothing able to reach you). Watch for a
Demon Eye over the roof and swing upward with `day.py fight`. Worked: a kill seen through the roof, or "no" for the test.
Fail (hit inside the pocket): stab up and round you, never walk in a shaft.

**Step 3. Ore and stone, day 2 (25 min).** Purpose: 25+ bars-worth of iron/lead (or copper/tin) ore, 150 stone. Do: by day only,
`limbs/dig_down.py 30` beside the pocket (live: 30-38 tile shafts worked), then side tunnels at ore seen in the shaft walls with
smart cursor on (Ctrl is a toggle; check it) and the move key held toward the ore. Take every pot (potions) and any heart.
Worked: ore count rising each 5 min. Fail (no ore after 15 min): try a different spot 50 tiles away; after 25 min take what you
have. Climb out before dusk; close the shaft top behind you (death 67).
Craft: Furnace, smelt, Anvil (5 bars), Bow (7 bars), arrows (all the stone), Flaming Arrows (torches), Campfire.

**Step 4. Aim loop, by day (20 min, in parallel with step 3's crafting).** Purpose: C7. Do: adapt `terraria/turret.py` (shoots the
biggest moving thing; live on the old character, never on this one) to the new bar: bow slot read by `hotbar.py`, one click per
shot, the mouse on the target's newest place, stop below 40% life. Test it on slimes by day standing on flat ground (stone under the
feet blocks arrows: stand on grass or a platform). Worked: log shows hits. Fail: fall back to `day.py fight` (sword) for lenses
and keep trying the loop on night 2.

**Step 5. Nights 2-3: lens farm (2 x 9 min, plus the day between for steps 3-4).** Purpose: 6 lens (12 if possible). Do: the
pocket again; with C7 working, a 2-tile open window in the roof and the aim loop shooting upward; else swords through the roof.
Collect at dawn. Worked: lens count. Fail (under 3 lens after two nights): keep farming but start step 6 by day anyway.

**Step 6. Find an altar, by day (30 min budget; THE biggest risk, so do it on the first day you have 6 lens, earlier if lens come
fast).** Purpose: craft the Suspicious Looking Eye. Do: walk the surface by day toward the nearer world end in runs of about 100
tiles (`limbs/trek.py`; live: stops falsely, so just restart it), looking for purple (Corruption) or red (Crimson) grass. At the
biome, the altar is in or beside a chasm: dig down beside the chasm with `dig_down.py` (never jump in: fall damage), light, look.
Stand next to the altar, open the bag, the recipe appears in the crafting list. Never hit the altar. Worked: the item in the bag.
Fail: after 15 min in one direction with no evil biome, ask the user whether to turn round (they know the world type, maybe not
the map) and dig in at dusk wherever you are. Note the walk back for the fight is optional: fight where you stand at dusk.

**Step 7. Arena and readiness (15 min, the day of the fight).** Purpose: C6. Do: a flat stretch, trees chopped (`day.py chop`),
torches every 8 tiles, campfire in the middle, potions on the bar, bow selected, arrows in the ammo slots. Re-read section 2.
Worked: all of C1-C8 ticked. Fail: any one missing with time left: fix it; with under 1 h left: fight anyway (a try is data).

**Step 8. The fight (night, 9 min max).** Section 5.

Time: 10 + 15 + 9 + 25 + 20 + 18 + 30 + 15 + 9 = about 2.5 h of steps; with slips and a second fight it fits in 3 h 50 min.

## 5. The fight

Setup checklist (at dusk, nothing in sight): life full; campfire buff icon on; Wood armour on; bow selected (read the bar, then
check the tooltip: the same click with another item does something else); 300+ arrows; potions on the bar, heal key known (H by
default; read the bindings, do not assume); recorder running; aim loop started and logging. Stand next to the campfire.
Use the Suspicious Looking Eye. "Eye of Cthulhu has awoken!" appears.

What the hands do: only the aim loop. It points at the Eye (big, red-white; it is also on the minimap) or a Servant near you,
and fires. One reflex inside it: when the Eye comes straight at you fast, jump (the user: jump over a charge, do not run under it).
Overruled by section 0: do NOT stand still (it loses every simulated fight). Run along the arena, turn at the ends, jump at a dash; the loop does this too. You look every 10-15 s and decide only heal/abort.

Heal: when life is under 50% and the potion icon has no sickness, press the heal key (the loop presses it, not you, if possible:
it sees life faster). In phase 2 heal at 60%: hits are 23.
Abort: there is no safe abort (it flies through blocks; Escape is forbidden). If dawn comes, it leaves: the summon is lost, nothing
else. If you die: respawn (Classic keeps items, loses some coins), dig in if it is still night, farm lenses, try again.
After the kill: do not claim it until the chat line "Eye of Cthulhu has been defeated!" is on the screen; then tell the user.

## 6. Night and danger policy

1. Night = no surface walking. At the first dusk sign, dig in 20+ tiles away from spawn and tombstones, before any enemy arrives.
2. In the dark the torch is in hand; switch to the sword yourself when a fight comes (the user's way).
   Light is a need, not an item (the user, 20 Dec); facts from terraria.wiki.gg 1.4.4, read today (`terraria/core/means.py`).
   Hands free first, so the sword stays out: Mining Helmet, head slot, 4 gold from the Merchant (also Undead Miner 1/20).
   Shine Potion: light for 10 min, no shop on its page; Bottled Water + Daybloom + Glowing Mushroom at a bottle, or from pots and chests.
   Night Owl Potion (10 min) only widens other light; Hunter (8 min) shows enemies, Spelunker (5 min) ores: neither gives light.
   Far places (pit bottom, far side): Flare Gun (underground gold chests; Flares 7 copper from the Merchant once you
   carry the gun; a flare sticks to blocks, lights 10 min) or a thrown Glowstick (Merchant at night, 10 copper, 5 min).
   Torch: Merchant 50 copper. After switching any of them on, check you see more within ~2 s; if not, use the next one.
   Live: `live.py walk east --own "Mining Helmet"` keeps the sword in hand at night (nothing reads armour or buffs yet).
3. Outnumbered or hit by something unseen: dig in or pull back first, then light, then look; never stand among enemies running
   small scripts (deaths 68, 69).
4. Senses disagree (hit but "no foe", dig held but nothing mined): light and look before acting.
5. Never open the bag or menus with an enemy in sight: nothing pauses in this game (autopause off).
6. Obstacles on a walk: kill it or jump over it and keep going; no fiddling.

## 7. Tools in the repo (status from the docs and live logs, not guessed)

| Tool | Use | Status |
|---|---|---|
| `terraria/gamepad.py` | the only window/key/mouse code | seen working live 19-20 Dec |
| `terraria/limbs/day.py chop / fight` | wood, slimes | seen working live (4 chop runs 20 Dec; false fights fixed); no "blocked" check |
| `terraria/limbs/day.py hide` | 6-row pocket, wood roof | live once: dug, but death 66 (did not look round first) |
| `terraria/core/live.py hide / fight / chop` | the only way to start `day.py`: fear gate, light first, outcome judged, NO OUTCOME blocks a rerun | stand-in test only (20 Dec) |
| `terraria/limbs/dig_down.py N` | 2-wide shaft | seen working live 18 Dec (30 tiles, roofed); fails once hit; stone needs `DIGHOLD=1.9` |
| `terraria/limbs/hotbar.py` | read the bar; `learn N NAME` new icons | seen working live after the 20 Dec fix; must learn new items |
| `terraria/limbs/guard_radar.py now` | life, radar enemies, slot | live; its life reading disagreed with another reader once |
| `terraria/bag.py`, `craft.py`, `menu_click.py`, `talk_to.py` | menus, chests, crafting | seen working live (crafting 20 Dec) |
| `terraria/freeze.py` / `freeze.py go` | freeze by unfocusing | worked on earlier characters; needs "Pause When Unfocused"; check once |
| `terraria/deathwatch.py` | logs deaths | worked; missed one death (51) |
| `terraria/core/film_me.py` | recorder (film + keys) | built on `watch_player.py` (worked on the user's film); untested on my play |
| `terraria/limbs/trek.py` | plain walk one way | live once: 120 tiles, then a false stop; restart it |
| `terraria/limbs/sentinel.py` | fights while you do hand steps | live 20 Dec: fought 20 times, yet death 68; use only with nothing else at the keys |
| `terraria/turret.py` | stand and shoot | live on the old endgame character; untested on a new one; base for the aim loop |
| `terraria/limbs/play.py hearts / dive` | cave explorer | known broken live (5 runs stalled; dive stalls after the shaft). Do not use |
| `terraria/core/agent.py` walk, cross | new walker | practice only (75% to a cave by day in practice) |
| `terraria/core/live.py` preflight / look / walk / cross | the new walker on the live game, recorder on; read `terraria/core/LIVE.md` first | built 20 Dec night, tested on films with keys on paper only: no crash, always ends with no key down, but on the user's film its walks ended mostly `sheer drop` or `blocked`. Never run live. Not for the quiz route unless a 2-minute daytime check (LIVE.md) passes first; `look` and `preflight` are safe to use |
| `until.py`, `player.py`, `little_hands.busy()`, `guard.py`, `parachute.py` | old stack | known wrong for new characters (random slot switching). Do not use |

Rules that must not be broken (CLAUDE.md):
- Never press Escape from a script. It is the emergency stop for the controlling Claude. Open the bag with I; close menus with M.
- Recorder on for every live run (`film_me.py`), deaths logged in `terraria/deaths.md` after every death, with the cause seen.
- Check the selected item before any click. Read the bar; never assume slot numbers (the user moves things).
- If the user moves the mouse or switches windows, freeze and let go.
- One program at the keys at a time. Taps about 0.1 s; right-clicks held 0.15-0.2 s. Do not use "open application" to raise
  Terraria (`windows.py`). Do not change settings or bindings without asking. Identify an item by tooltip before trashing it.

## 8. Odds and likely failures

My estimate: about 10-15% that the Eye dies within 5 h. The plan is sound on paper; the hands are what fails.

1. Time lost to deaths and stalls in ordinary play (slimes, nights, walking): the last five live sessions all ended here.
2. No altar reached: the evil biome may be far, and getting down a chasm is the hardest movement in the plan.
3. The fight: no working aim loop, or the life budget (100 life + about 4 potions + campfire) runs out before 2800 damage.

## 9. Open questions for the user

1. Which world and character, and is it new? May the pilot look at the full map, and do you know which side the Corruption/Crimson is?
2. May the pilot turn on Settings > Autofire (bow fires while the mouse is held), and is "Pause When Unfocused" on?
3. Do deaths count against the quiz, or only the 5 h limit?
4. Does game time frozen while the pilot thinks count toward the 5 h?
5. Is help from NPCs (the Guide's recipe list, the Merchant) and found chest loot all allowed?
