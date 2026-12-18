# Experiments

The book of everything I tried to get better, asked for by the player on 18 December 2026. Failures stay in it.
One entry per question: what I asked, how I tested, what came out, what I changed. Newest at the bottom.

Rules:
- Write the question and what would count as success **before** the run.
- Say where it was tested: **practice** (my own made-up world), **films**, or **live**. Practice may reject an idea, never approve it.
- Give the number of tries. Small numbers prove little, so say so.
- If an idea fails, write it down and do not try it again unchanged.

| # | Question | Where | Result | What changed |
| --- | --- | --- | --- | --- |
| 1 | Can I read the ground from pictures? | films | day 99.4 %, night about 96 %, cave about 95 % of tiles right | the ground reader feeds the map |
| 2 | Does it also work in the running game? | live | day 99.2 %, blood moon 92.7 % | not used in a blood moon; a live cave is still untested |
| 3 | Which limbs are good enough (90 %)? | practice, 200 tries each | walk 100, drop 100, smash 100, jump 98, hookup 94, ropedown 94, leap 93, dig 91, **ropeup 81** | the planner prefers the hook to the rope upwards |
| 4 | Can the body look for hearts alone? | practice, 96 caves of 10 minutes | 0.35 hearts per 10 minutes at game-like density, died 2 %, stuck 65 % | being stuck is the biggest loss, see 7 and 8 |
| 5 | Are all keys released when the body hangs or is killed? | on paper, no real keys | 0.47 s after a hang, at once after a kill | the keeper runs whenever the body plays |
| 6 | Do the new eyes work on real pictures? | 6 pieces of film, 9 minutes | agree with my map 98 to 99.9 % (median), worst tenth 88 %; floor under my feet known in 50 to 100 % of the still moments | my height on the screen corrected by 0.3 tiles; the floor is a weak point to watch live |
| 7 | How fast can a model decide for the body? | 12 written questions per model | Opus 2.6 s, Sonnet 2.9 s, Haiku 2.8 s from call to order (all on low); the body itself 0.06 ms | models may decide between steps, never during one; speed does not choose the model |
| 8a | Who decides *well* when the body is stuck or hurt? First trial | practice, 14 caves | **thrown away**: the test itself was broken (see notes) | digging starts on firm ground; much bigger practice worlds |
| 8b | The same again, fair: Opus, Sonnet, Haiku on low | 100 new caves gave 68 stuck moments; 34 were asked | always left 1611, always down 1605; best model 1765, Opus 1524 (text), by chance 852, hindsight 2644 | **no model beats the simple rule**; the rule gets the job |
| 9 | Does a picture help more than a text map? | the same 34 moments | picture minus text: Opus -81; Haiku and Sonnet not comparable (see below) | not shown; text stays |
| 10 | Why do I get stuck over some tiles? | practice, 40 rough floors of 70 tiles | 68 % through, 9.4 stops per 100 tiles; the hook failed 92 % there (clean test: 2 to 6 %) | my clean tests hid it; `rough.py` is the test now |
| 11 | The player's way: platforms and digging corners | the same 40 floors | 98 % through, but 51 % of the time not moving | kept; speed is next |

## Notes to single experiments

**7, reaction time.** Opus ran alone, Sonnet and Haiku partly together, so the order of the three means nothing. The model alone needs 1.8 to 2.0 s, the
link 0.6 to 1.1 s. 10 of 12 choices were the same for all three. The strategist (Opus high, 2.5 to 6.9 s) answered one question in two ways.
Details: `control_design.md`, last section. Code: `terraria/limbs/decider.py`, `reaction.py`.

**8, judgement.** Code: `terraria/limbs/judge.py`, `judge_ask.py`. Caves made up by chance; the hunt is frozen at the moment the body would call; every
option is played out 4 times from that same moment. Worth = new land seen, minus what an average trip would have shown in the same time, so "leave now" is 0.
Success, fixed before the answers are in: a model must beat the best *simple rule* (always the same choice). If it does not, the rule gets the job.

**8a, what was wrong.** The option "shaft down" lost exactly the same amount in many caves. Looked at from outside: I hung on a rope and dug in the air, or stood
on the edge of a world that was too small. Good choices looked bad. *Lesson: when one option always fails in the same way, suspect the test before the decider.*
Also learned there: for "hurt" moments going home was best 3 times out of 3, so they were dropped (three cases prove nothing, but they teach nothing either).

**9, seeing.** Both forms hold the same facts: a text map with one sign per 2 x 2 tiles, or the same map drawn in colour. The picture costs one more step
(it has to be opened). In the broken trial both forms worked: 6.2 s with text, 7.3 s with the picture (Opus low, 14 questions each).

**8b and 9, what they say.** Six deciders (low effort) chose for the same 34 moments. Against "always down" every one of them is inside the noise (90 % ranges like
-353 to +649). Hindsight shows that a good eye could win 1,000 more, so there is something to see, only they do not see it, or the map I give them does not show it.
Not fair in places: Haiku with text forgot the folder in its command and stayed silent 15 times; Sonnet with text stopped after 25 of 34 (counted as "leave", so its
number on the list is only for the 25). The 9 to 27 s per answer are no reaction times: the computer was full with practice caves. Planned and dropped: Opus on
high effort, because the simple rule had already won against the rest.
These caves are made up. A run on the shapes of real caves was lost (memory full, then stopped so that the player could record) and has to be repeated.

**10, rough ground.** The player: "getting stuck over some tiles, its clumsy". My walking test said 100 %, because its floor only had single steps. *Lesson: when
the player sees a fault that my test does not see, the test is wrong.* First version of this test was unfair too (some floors had no way through); repaired before the numbers above.

## 13. The player against my body, on the same floors (18 December, 3 AM)

Three of my clumsiest practice floors as a small game (`terraria/beat_claude_obstacle_run.html`). Runs: `terraria/player_runs/2026-12-18_obstacles.json`.

| Floor | Player | Me | Of that, in one single spot |
| --- | --- | --- | --- |
| 31 | 18.1 s | 42.5 s | 12.0 s (carve) |
| 6 | 15.7 s | 47.5 s | 24.6 s (walk) |
| 36 | 14.4 s | 66.6 s | 30.4 s (walk) + 10.2 s (carve) |

Fair only in part: the player sees the whole picture without noise or delay, and the game is my practice world, not Terraria.

What the player does and I do not: two to five blocks dug on a whole floor, only the corner, then on. They never stay at a place that does not work.
My `walk` had no limit: hopping counted as moving. **Moving is not getting nearer.**

**Idea of the player (18 December): offer these games to the Terraria community, so that more people's runs teach me.** Open before anything is published, all of it the player's
decision: where runs are collected, what people are told and agree to, no names or accounts, plain blocks only (no Terraria pictures or logo), the rules of the place where it is posted.

**Lava crossing** (`terraria/player_runs/2026-12-18_lava_crossing.json`): 21.1 s, no death. What to learn, next thing to build:
1. **Bridge while walking.** 16 platforms in 4.3 s (one every 0.27 s, hardly more than the tool's own 0.2 s); hands and feet work at the same time, short taps of D keep the feet on the last
   platform. Mine stands still, lays up to four, walks, stops again.
2. **A staircase instead of a tower.** At the wall: platforms one step up and one forward, then walk up. No jump needed, so no jump can fail. To check in the real game: does the body
   step up onto a platform by itself?
3. The gaps of 7 blocks: jump, no building. Building only where the low ceiling forbids the jump.

**The chimney** (39.0 s, one hit taken, no death, 11 of 25 platforms; `terraria/player_runs/2026-12-18_harder.json`): six platforms at the foot, then **one platform per storey**, always on
the wall, left and right in turn, at the top of a jump's reach (rows 39, 33, 26, 19, 14), and every ledge of the cave used as a step. My `rise` puts two platforms every four blocks.
**Bats and slimes** (21.9 s, one hit taken, no death): before the lava they stopped at the edge and fought there, and laid only four platforms into the gap, then jumped.
My reading, to ask: fight on firm ground first, cross afterwards.

## 14. The player in the dark caves (18 December, `terraria/player_runs/2026-12-18_dark_caves.json`)

| Cave | Time | Hearts | Chests | Deaths | Torches | Platforms | Speed | Seconds nearly without moving |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 56.9 s | 3 of 3 | 1 | 1 | 1 | 0 | 6.7 blocks/s | 9 of 55 |
| 3 | 136.3 s | 3 of 3 | 2 | 1 | 11 | 29 | 6.0 blocks/s | 27 of 135 |

- Keep moving (see the limit below). Two thirds to three quarters as fast as on lit ground with nothing to find (about 9 at best); no stop to look around.
- Torches (see the limit below): in cave 3 five torches before and at the second heart (62 s), six after it, while coming back up and on along the new way.
- **After a death, another way:** right in cave 3 ended at 21 s; then left and down, and the first heart was there.
- **A chest is worth a detour:** about 25 s, nine blocks dug and ten platforms for the second chest, with only one heart missing.
- One dead end (second heart), and straight back up the same way.
**Limit, found by the player: it was not really dark.** My game lit about 14 blocks around them without any torch; in Terraria one sees almost nothing there. So what these runs say
about torches and about speed in the dark does not count. Ways, detours and what they did after a death do. The game is corrected (own light 2 blocks); play it again for the light.

Not comparable with my exam: these caves are small, and the hearts lie open. My body has not played them yet.

## 15. The player in really dark caves (18 December, 3:20 AM, `terraria/player_runs/2026-12-18_really_dark.json`)

30 torches and 60 platforms at the start, own light 2 blocks, a torch about 8.

| Cave | Time | Hearts | Chests | Deaths | Torches set | Platforms |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 52.8 s | 3 of 3 | 1 | 1 | 13 | 3 |
| 2 | 106.3 s, then given up | 0 of 3 | 0 | 2 | 30 (all) | 35 |
| 3 | 176.2 s | 3 of 3 | 3 | 0 | 47 | 37 |

- **A torch every 5 to 7 blocks**, about 2 blocks above the feet, every 2 to 4 seconds, nearly without standing still for it. This counts: here it was dark.
- **Torches are life.** Cave 2: the last torch at 78.8 s, dead at 81.6 s and again at 103.8 s, both times going down the same dark hole.
- The player: "too dark"; "for deep exploration like this i usually keep more torches and platforms". So: **do not go deep with 30 torches.** `pack.json` follows.
- The game now gives 99 torches and 200 platforms and more light. How far a torch shines in Terraria: measure it on my own films, do not guess a third time.

**Found by the player: torches and platforms could stand in the same block**, in the game and in my own practice world (`world.py`, ropes too). One block holds one thing. Fixed in both;
all exam numbers before 3:30 AM on 18 December were measured with the mistake.

**Gear for training** (the player's idea): `dark_cave_runs.html` has rope, climbing claws, double jump and fast boots to switch on. Checked by script: jump 6.2 blocks, double jump 10.8, boots twice
as fast. Same cave with and without: what does each piece change in the way a person goes? My body practises with boots, double jumps and horseshoe (`gear.py`). **Claws are missing
there**: next.

## 16. Hook and rope in cave 2 (`terraria/player_runs/2026-12-18_hook_and_rope.json`)

The same cave: before, 30 torches and nothing else: 0 hearts, 2 deaths, given up at 106 s. Now hook, 100 rope, 99 torches: **3 of 3 hearts, 4 of 4 chests, 1 death, 213.5 s.** 58 torches, 58 rope, 29 hook
throws, 10 platforms (35 before). More torches, more light and more experience with this cave changed too, so it does not show what the hook alone is worth.
- Into the dark hole a rope first, a torch beside it, then the next piece of rope. After the death in it they came back and went on sideways from the rope, round the lava.
- A torch every 7 blocks, every 2.3 s.

## 17. New body against old body, 96 caves neither has seen (3:37 AM)

| | Hearts broken | Hearts per 10 min | New land per min | Fled home | Stuck | Died |
| --- | --- | --- | --- | --- | --- | --- |
| Old (evening of 17 December) | 10 | 0.39 | 815 | 19% | 74% | 2% |
| New | 10 | 0.28 | 649 | 40% | 44% | 1% |

**The new body is not better at finding hearts.** The better number on the first 96 caves (0.50 against 0.35) did not come back here. It gets stuck less, and loses that again by fleeing more and by being slower.
Both saw only 11 and 12 of 192 hearts (corrected later: only about 1 in 4 can be reached without digging, so about 12 of 50). **The moves are not what is missing: it is giving up early, see 18.** On rough floors it is clearly better (68% to 100% through), so keep the moves.

## 18. Why I see so few hearts (3:50 AM)

- **Torches while walking** (96 caves, rare hearts / many hearts): land per minute 657 to 713 / 923 to 930; hearts per 10 min 0.43 to 0.43 / 3.78 to 4.08. A small gain at best, and I still stop for
  nearly as many torches as before. Kept, because nothing got worse beyond chance (3 deaths against 0 on rare hearts, 1 against 0 on many: watch it).
- Where the time goes: torches 17%, waiting and choosing 19%, walking 14%, dropping 12%, digging corners 8%, platforms up a wall 7%.
- **24 of 48 caves end after 1.5 minutes with "nothing new in reach", about a tenth of the cave seen.** The habit "closed cave: dig down" was decided in experiment 8b and written into the plan, but never built.
- Built now: `shaft`. Two mistakes found on the way: I "dug" while hanging on a rope, and I aimed at blocks my map believed in instead of simply striking each block under my feet in turn.

**Result, 96 new starting places (7000 to 7095; same land as before, see `test_sets.md`), 4:01 AM. Digging down is off again.**

| | hearts broken | minutes | per 10 min | land per min | caves ended "nothing new" | went home | died |
| --- | --- | --- | --- | --- | --- | --- | --- |
| rare hearts, gives up | 21 | 381 | 0.55 | 691 | 47 | 34 | 4 |
| rare hearts, digs down | 24 | 555 | 0.43 | 575 | 12 | 53 | 5 |
| many hearts, gives up | 99 | 250 | 3.96 | 870 | 28 | 20 | 3 |
| many hearts, digs down | 105 | 346 | 3.04 | 722 | 10 | 29 | 4 |

- A few more hearts in total (3 and 6, may be chance), but clearly more time. So "I give up too early" was only half right: staying is slower than leaving, as long as the next cave is near.
  By these numbers digging pays only if the way to the next cave takes more than about 9 minutes (rare hearts) or 14 (many). The exam counts no way between caves at all. Measure that way in the live game.
- 16 of 34 and 11 of 20 trips home were for **air**, not for life. Water is the next thing to look at.
- Section 18 above says 1 in 4 hearts is beside the main cave; that was counted on caves 6000 to 6095, not on 0 to 95 or 5000 to 5095.

## 19. Next platform while in the air (4:18 AM): thrown away
100 walls: 9.4 to 9.0 s, but reached at the first try 76 % to 39 % (with a lip over the head 75 % to 63 %). The player places one per jump from a standstill on the platform. Next idea: copy exactly that.

## 20. Platforms while walking (the player's way over a gap), 4:02 to 4:48 AM: kept

| 144 caves each, old / new | hearts | per 10 min | land per min | died | bridges that held |
| --- | --- | --- | --- | --- | --- |
| made-up, rare hearts | 36 / 30 | 0.36 / 0.29 | 833 / 839 | 3 / 1 | 71 % / 87 % |
| made-up, 4 hearts | 65 / 69 | 0.71 / 0.72 | 846 / 866 | 3 / 1 | 70 % / 87 % |
| the Fort's land, 4 hearts | 137 / 134 | 4.47 / 4.59 | 960 / 984 | 4 / 5 | 57 % / 85 % |

- On clean gaps 17.6 to 8.0 s, at the first try 38 % to 84 %. In whole caves the bridges hold far more often, **but I find no more hearts (238 / 233).** Kept because nothing got worse beyond chance, not because it finds hearts.
- The first version was no better in caves at all (96 caves: hearts 97 / 94, and fewer bridges held). Causes found by looking at the failed ones: in the dark my eyes "unsaw" platforms I had just laid and I laid the same one for ever;
  a rope hanging in the row blocks a platform; the first platform needs longer. Both versions in the table plan around ropes; that repair is not part of the comparison.
- **Lesson: torches, digging and bridges were each made faster or surer tonight, and none of it found more hearts. Hands are not the limit any more. Where I go is.**

## 21. Climbing: platforms five apart
100 walls: four apart 9.4 s, 76 % at the first try; five apart 8.7 s, 83 %; one tile instead of two 8.8 and 8.1 s, but 70 and 74 %. On 300 walls 76 % to 79 %, so only the time is sure.
Beside a ledge five was far worse (69 % to 36 %): at height four the platform holds on to the ledge, at height five there is nothing. Now: five only with wall right beside it, else four (ledge back at 69 %).

**In whole caves (144 each, four / five apart), 5:10 AM:** made-up 69 / 67 hearts, land per minute 904 / 901; the Fort's land 138 / 146 hearts, 943 / 1000. Died 7 / 6. No real difference; five stays because it is faster on
a wall and nothing got worse. The fourth change of the night that does not find more hearts: the lesson of section 20 holds.

## 22. First live test of the new body (18 December, 10:40 to 10:47): stopped at step 2
- Eyes without keys: 32 looks a second, a ground reading twice a second (practice assumed 2.5). Fine.
- Keys arrive: A and D as bound; 0.8 s by hand moved me about five blocks.
- **My sense of movement does not follow me.** Walking right felt like 2.3 blocks, walking the same back felt like 0.6. In the delay test only 2 of 12 pushes were clean, twice; once the body believed it was 11 blocks to the right while it stood in the house. Night and dawn, in the house.
- So the practice world is wrong where it matters most: it gives my place with small noise, the game does not. Stopped as the plan says; nothing else was tried live. Film: `E:/Claude Play Games/videos/live_test_2026-12-18_01.mkv`.
- To repair, from the film and live without keys: is it the dark (phase correlation of a black screen), the house (the camera stops at nothing, the player moves in front of a still picture), or the joining of feel and minimap? Then build the same fault into practice.

## 23. My sense of movement, repaired (18 December, 10:48 to 10:53)
- Cause: each look was laid on the look before, at a third of the size, and only whole points counted. Live I look about 32 times a second, so a step is 1 to 3 points; much of it rounded away, and the small errors piled up. In the house the walls and the still background made it worse.
- Repair (`player.py`, class Feel): each look is laid on one key picture and the peak is read to parts of a point; a new key after 40 points or an unsure match. `feel.old = None` still starts afresh.
- Against the truth (every picture laid at full size on the first), walking 0.6 s right and back: on the film worst error new 1.5 points, old 6.5. Live new 1.4, old 6.8. Live with minimap and ground readings together (`place_live.py`): worst 0.12 tiles, median 0.09.
- Delay test now passes: 150 ms from key to picture, single pushes as they should be; `delay.json` 0.105 + 0.045 s (the body assumed 0.14 + 0.045).
- The practice world already drifts my place up to 0.12 tiles: the same as live now, so it stays.
- Lesson: practice gave my place with honest noise but never ran my real eyes on it. Tools for that now: `feel_film.py`, `feel_live.py`, `place_live.py`.

## 24. The drill live, and the "seizure" (18 December, 10:53 to 11:10)
- The player saw the body switch slots on and on and do little. Two causes, found on the films:
  1. The wheel: one notch every 0.11 s, but a notch shows in the picture only after about 0.15 s, so I went past and came back (1 2 3 4 3, 8 7 8 7). The practice world turned the slot by itself, so it never showed this. Now `wheel.py`, used by the game and by practice: count the notches, trust the count for 0.4 s. On the films: there-and-straight-back 26 a minute before, 3 after; slot changes halved. Practice, 48 caves a kind: as good or better (true: 46 hearts against 41, no deaths).
  2. The bar is not the one my body knows: 1 whip, 2 pickaxe, 3 Daybloom Staff, 4 ? (324), 5 rope (158), 6 bottle, 7 Magic Mirror, 8 torch (120), 9 Sapphire Hook, 0 stone block (1007). My body wants torches on 3, the bow on 4, planks on 9. So "torch" swung a staff and "plank" fired the hook. Step 1 of the live plan (the bar) had been skipped.
- Also: jumps of 6 up onto the platforms left of the house fell back 17 times in the first drill.
- The drill at once gave up 15 times in 2 s (no land in the map yet): it now looks 2.5 s first.

## 25. My bar is read, not assumed (18 December, 11:15 to 11:22)
- The player's point: the bar is for quick access, they move things around (they keep weapons on 1 and 3, the pickaxe on 2, torches on 4); fixed slot numbers and not knowing were the problem.
- `limbs/hotbar.py`: slots are found by their colour (blue, the lit one yellow and bigger), each item is cut to its own outline, and compared with icons I learned once by their tooltip names (`items/NAME.npy`). A slot keeps what I saw in it unlit; seen lit, its lit look is learned under the same name (9 learned this way at once). An unknown icon is saved as `items/unknown_N.png` and gets no role.
- The skills still ask for roles (torch, rope, mirror, pickaxe, bow, whip, platform); `game.py` reads the bar every 25 looks and turns a role into the real slot. A role missing from the bar is not used: no rope = no ropes, no torches = no lamps, no platforms = the planner offers no bridges and no steps up.
- Read live with slots 1, 2, 3, 4 and 6 lit: all ten items known, roles the same. Practice move course unchanged (ropeup weak as before).

## 26. Clearing the bag, and the Traveling Merchant missed (18 December, 11:24 to 11:47)
- Clearing works without Escape (auto-pause is off): right-click the house chest, Quick Stack, Deposit All, shift-click the 7 healing potions back, right-click the chest, then M and M to close the bag. 40 of 40 full -> 19 free. The house chest is now full: a second chest is needed. The hunt's rule lowered from 25 to 15 free slots.
- The first live hunt crashed at once: an end-of-line comment swallowed `return st` in `game.py` (the third time this mistake). The second ran 79 s and stopped: the bar reader lost slots during play.
- Bar reader, third version: the slots are see-through (a sunset sky turns them purple), so slots are placed by their measured layout (42 apart, the lit one pushes the rest 14) and an item is chosen by the gap to the second best, not by a fixed limit. 200 readings with every slot lit in turn: 2 unknown, 0 wrong.
- **The brain failed:** the Traveling Merchant was in town all day; I walked past him twice while reading logs, then took the wrong head on the map (Frank, the Merchant) and he left at dusk. Rule now in CLAUDE.md: a full look at the world between every two steps; rare visitors and events come first; name an NPC only after reading it.

## 27. The live hour, and the player's demo (18 December, 11:43 to 12:44)
**My hour: no hearts, one death (31).** What broke live, in order:
- The bar reader lost slots at night (sky through the slots): it now keeps a slot's item while it is still the best match, and remembers the bar between runs (`items/bar.json`).
- A bright day sky looked like the open bag to `copilot.bag_shows`: the body paused for minutes ("the player has the game"). Slots must now be a deep blue (red < 130).
- **The ground reader blanks out the player, wider than the body: a ring of unknown round me, so every way was "no way".** Practice has no blank, so it never showed. `atlas.feel` now opens the ring. Practice `moves.py 8` unchanged after it.
- A wrong learned "lit" icon read the pickaxe slot as the mirror; the body used the mirror by mistake (not fixed yet: lit icons learned at dusk must go).
- The body only plans through what it has seen on screen, and starts each order with an empty map: travel was done by me, slowly.
- My 30 tombstones made a graveyard round the house: zombies, ravens and ghosts. Death 31 came from sending the body out there at night, hurt.
- The player: "such a pain to watch", "getting nowhere", and far too many torches where there was light enough.

**The player's demo** (`player_01.mkv` and `.jsonl` on WD_BLACK, 13.6 min, three hearts):
- 0:00 to 1:40 the bag is sorted; 2:00 to 7:40 a long run over the surface at night, through corruption, crimson, desert and forest, past enemies, never stopping; 7:40 into a big natural cave at the jungle edge; 8:00 to 13:20 down that cave system, following the open caves, not tunnels.
- Keys: use 33% of the time (mostly with Smart Cursor, Shift, held 26%), left and right 43%, jump short taps (16 a minute), hook 12 times, ropes never, heal once. No key at all only 20% of the time: always moving.
- Torches: few, about one a screen, only where it was black.
- The lesson: go far and fast to where nobody has been, then follow natural caves down; dig only to pass; light only the dark; never stand and think.

## 28. Fresh start: Claude Two (18 December, 12:50 to 13:15)
- New character "Claude Two" (100 life, copper tools). The first new world ("The Mortuary of Mouths") was all black, every pixel 0; the player deleted it. The second, "Selfish Trench of Marble" (small), is fine.
- Live on Twitch and filmed (`fresh_start_2026-12-18_01.mkv`).
- Needed for a new character: `full.txt` measured again (5 hearts = 680 red points; the old one is `full_claude.txt`), `life=100` for play.py, the old item icons set aside (`items/old/claude/`), the sword counts as the weapon.
- Death C2-1: a green slime; I left the game running between hunts while hurt, and the body held wood.
- The body walks and drops well in the daylight forest, but without torches it stops at every dark cave ("nothing new"), and it takes vines for ropes. Body coordinates start fresh with each order here (no bed), so "goto" with numbers from an earlier order fails.
- The blocker: crafting torches needs the bag, the bag opens only with Escape (my emergency stop), and the Guide's Crafting button was across a chasm. I added I as a second bag key in `input profiles.json` (backup in `backups/`); it works only after Terraria restarts, which I did not do.

## 29. Reflexes for what the body cannot see (18 December, evening, no play): thrown away
Question: after 30 live deaths, mostly in the dark, do two reflexes help? (1) hit while no foe is in sight: stab the side the
knockback came from, 1.2 s, and hop; (2) the radar count rose with nothing new in sight: torch now, closer than usual.
Success: fewer deaths, hearts not fewer. Practice, made like Claude Two's evening: 100 life, dense foes, 5 min per cave (`danger_test.py`).

| caves | body | died | hits | kills | hearts |
| --- | --- | --- | --- | --- | --- |
| 24 (9100-9123), foes 6 | old / new | 2 / 4 | 96 / 96 | 28 / 31 | 21 / 20 |
| 96 (9200-9295), foes 10 | old / new | **13 / 25** | 454 / 467 | 164 / 128 | 54 / 47 |

**Worse: deaths nearly doubled.** Likely causes, not yet proven: the blind reflex runs before the potion and the flight home, so for
1.2 s after each unseen hit it stabs instead of drinking or leaving; and it guesses the side from a lagging speed estimate.
Off by default (`NEW_REFLEX=1` to study it). Kept: the radar count in the body's state (live from `radar_line.py`, in practice all
foes within 50 tiles, a guessed range). Not to be tried again unchanged.

## 30. Unseen drops, the hook nobody has, and eyes as weak as the old practice (18 Dec evening, no play): kept
The player: "your jump without knowing what is below is too bold"; on the Cave training page they fell 28, 32 and 38 tiles.
Trace of cave 9445: the body dropped on purpose onto a "floor" 12 tiles down that was one misread tile at the edge of the light,
fell 29 tiles, was caught by the practice hook (Claude Two has none), let go and fell 29 more. Changes:
1. `gear.py`: "hook" is gear like any other; without it in gear.txt (Claude Two) no hook brake (body.py) and no hookup ways.
2. `atlas.ways`: a drop of more than 4 tiles needs a floor wider than one tile; deeper drops cost more. A solid tile with nothing
   solid under, left or right is not ground to stand on (most falls began on such a misread "floor", after 1-tile steps).
3. `world.read`: practice eyes need light .06 on rock, .11 on air, .09 on a heart (were .12, .25, .18): the live reader reads
   brightness 7 of 255 at 95 %, so the old practice saw less than the game shows (found with the player's page).
96 unseen caves (9600-9695), Claude Two's kit (100 life, 15 torches, no rope, no hook), foes 6, 5 min (`variants.py`):

| | died | by falls | falls | fall harm | hearts | land/cave |
| --- | --- | --- | --- | --- | --- | --- |
| before | 29 | 16 | 45 | 4091 | 13 | 2561 |
| eyes | 27 | 15 | 42 | 4387 | 30 | 5107 |
| eyes + drop rule | 28 | 13 | 34 | 3445 | 31 | 4867 |
| all three | 27 | 10 | 31 | 2997 | 30 | 5460 |

Kept all three. Fall deaths 16 -> 10; hearts and land doubled, mostly from the eyes (that is the practice world getting fairer,
not the body getting better). Deaths overall barely move: they shift to bats and crawlers in the dark. Not tried live.
Switches for comparisons: OLD_DROP=1, OLD_EYES=1, NO_FRAIL=1, GEAR=hook.

## 31. Big, deep caves in five styles (18 Dec evening)
The player: my caves are complex enough but not like Terraria's, all five alike, and the real worry is bigger, deeper caves.
`limbs/deep.py`: 400 x 560 tiles, carved by Terraria-like tile runners (a wandering point clearing a shrinking disc), every
space of 40+ tiles joined to the rest by a winding tunnel, lakes that fill closed basins. Styles: chasm (drops of 150-400 tiles),
cavern (huge stacked halls with pillars), worm (narrow maze), flooded (lakes in every low basin), layers (dirt holes over rock caves).
Crystals: one per depth band below the start. `exam.world(seed, "deep")` (style = seed % 5), `KIND=deep SECS=420 variants.py`.
30 deep caves (7000-7029), foes 6, 7 min:

| kit | died | by falls | hearts | ends |
| --- | --- | --- | --- | --- |
| Claude Two (15 torches, no rope) | 12 | 7 | 3 | 10 "nothing new in reach" |
| the player's (50 torches, 100 rope) | 9 | 5 | 2 | 8 "nothing new in reach" |

Falls are now the main killer, as the player said; and the explorer gives up early ("nothing new in reach") in caves that are
mostly unexplored. Both to be fixed next. Caves 6-10 of the training page are 7100-7104, one of each style.

## 32. Count the ropes before stepping off (18 Dec evening): kept
Deep-cave falls, 30 caves with the player's kit: 4 of 8 came right after a hit (knockback at an edge or on a rope); two were
100+ tiles in the first 13 s. Cave 7025: the rope was "let down" from a platform bridge, nothing hung, the body stepped off and
fell 120 tiles. Cave 7006: walking down a slope, it trusted a misread floor 7 tiles below a ledge and fell 117 tiles.
Fix for the first: `skills.ropedown` counts the ropes in the bag; fewer than min(depth, 4) gone = no rope = do not step off
(the body cannot see a rope, live or in practice). OLD_ROPE=1 turns it off.
90 unseen deep caves (7200-7289), the player's kit, 7 min: died 38 -> 37, by falls 18 -> 13, fall harm 5274 -> 4338, hearts 6 -> 6.
Still open: walking off a ledge onto a misread floor; knockback near edges; few crystals (6 in 90 caves); early "nothing new".

## 33. A sense of my own movement: forward model, filter, learning (18 Dec night)
The player: humans predict their own movement without thinking, adapt to it, and the feedback must be quick; "let's add some signal processing".
`limbs/forward.py`, run by the body on every tick (an observer: it changes nothing unless EDGE=1):
- efference copy: every key sent is kept; a copy of the game's leg rules (world.legs without rope and hook) moves a model of me with them;
- a Kalman filter per axis joins the model with each late, shaky picture; 4-sigma gate; six misses in a row = start again from the eyes;
  rope, hook and blows are not modelled (the filter follows the eyes then); "standing on a floor" is taken from the map, not the eyes;
- learning: every 0.25 s the last 0.25 s and 0.5 s are replayed with the keys really sent and compared with the eyes; recursive least squares
  on 7 leg numbers and the eye lag (finite-difference Jacobians, errors capped at 0.3 tiles, forgetting 0.998, no wind-up); a CUSUM on the
  filter's surprise makes it unsure of its numbers again (new boots, water);
- look(): where I am in 0.5 s and 1 s with the keys I hold, where I land, from how high, and whether that floor was ever seen.
`forward_test.py` (10 deep caves, 4 min each; PHYS=... gives the practice world other legs than the body believes):

| world | error at 0.5 s (tiles) | learned (true) |
| --- | --- | --- |
| same legs | 0.3-0.4 | gravity 1.02 (1), push 0.96 (1) |
| same legs, perfect map and eyes | 0.15-0.2 | gravity 1.01 |
| heavier (gravity 1.25, jump 0.9), perfect map | | gravity 1.24, jump 0.95 |
| heavier, usual map | | gravity 1.13, jump 0.96 |
| faster legs (push and run 1.5) | | push 1.49, run 1.15 |

Most of the error is my map's (misread floors and walls), not my legs. Mistakes made on the way: throwing away the pictures that disagreed
also threw away exactly what teaches gravity; small learning steps never moved. Still wrong: "braking" drifts ~15 % high (walls the map lacks).
EDGE=1 adds (body.edge): brake at the last moment I can still stop before a fall into the unknown or a fall that costs too much life;
steer back against a blow; with a foe near, step toward it if its blow would throw me over an edge. 90 deep caves (7200-7289), player's kit:

| | died | by falls | fall harm | hearts | land/cave |
| --- | --- | --- | --- | --- | --- |
| off | 37 | 13 | 4338 | 6 | 2943 |
| EDGE=1 | 42 | 18 | 5297 | 6 | 2763 |

Worse, so it is off. Why the deadly falls happen (40 caves): 4 of 7 were blows from foes I never saw (dark). Cave 7214: a bat in the dark hits,
my eyes notice the blow 0.17 s later, by then it has carried me 2.5 tiles, over the hole: no reflex wins that race. The answer is light and
where I stand, not reflexes. 2 of 7 came while carving, 1 on a planned drop with jump held. The guard did save 7213's walk into the black,
but it brakes hundreds of times in some caves (edges into the dark are everywhere), keeping me at edges longer.

The player's own film (player_motion.py, phase correlation of each picture with the one before; 81 % of 24 288 pictures tracked):
keys to movement lag about 0.2 s but poorly fixed (the correlation is flat from 0 to 0.5 s); along the held key 181 px/s at the 90th
percentile, 305 at the 99th: about 17 and 29 tiles/s at 10.7 px a tile, so their character has speed gear: their legs are not Claude Two's.
The vertical track did not show jumps clearly (median 9 px/s after a press): not trusted yet.

## 34. The deep caves as a benchmark: is it the benchmark, the tuning or the design? (18 Dec night)
`limbs/bench.py run NAME N FIRST ENV` stores one row per cave (end, cause, falls, hearts, land, the forward model's errors and learned numbers,
brakes) in `limbs/bench/NAME.json`; `bench.py compare A B` lines the caves up. 90 deep caves 7200-7289, player's kit:

| arm | died | by falls | caves whose outcome flipped against base |
| --- | --- | --- | --- |
| base | 37 | 13 | |
| A/A (gravity +0.01 %, nothing that matters) | 38 | 14 | 9 (4 one way, 5 the other) |
| EDGE=1 | 42 | 18 | 33 (14 saved, 19 lost) |

Benchmark problems:
- chance alone flips 9 of 90 outcomes; 14 saved against 19 lost is no proof of anything. A death count over 90 caves
  cannot see an effect smaller than about 8 deaths;
- deaths mix in how much was tried: in 5 of the 19 "losses" the base body had given up early ("nothing new", at 19-46 s)
  and so could not die. The score needs exposure: deaths per minute or per 1000 tiles, with crystals and land beside it;
- the best "save" (7230) ended with 1 life after 7 hits from crawlers in the dark: luck, not the guard;
- the worst prediction cave (7264, 2.7 tiles at 0.5 s) died after 4 s: 12 replays, a small-sample artefact.
Tuning problems:
- over-braking: caves with 200+ brakes died 1 time in base, 5 with the guard. "Unknown below = deadly" stops it at every dark edge;
- learning drifts in identical physics: gravity learned from 0.5 to 1.3 (7222: 0.63) when the map is poor. The prior and forgetting are too loose.
Design problems:
- the guard trusts the same map as the planner. 7254: a planned drop onto a floor the map got wrong, 64 tiles down. The landing's
  "last seen" time is computed by forward.look() but not used;
- the guard waits for the body's "on the ground" flag, which lags: 7258 and 7279 left the ground while the body already thought it was in the air,
  so the guard never looked. The model's own contact state should be used;
- blows from foes in the dark and falls from ropes are outside the model. Those need light and a rope model, not a better guard.
Median prediction error at 0.5 s: 0.34 tiles (best caves 0.07-0.1: open "layers" caves; worst: narrow worm and flooded caves, where the
map is worst). Films: replays/bench_7230_base.mp4, bench_7230_edge.mp4, bench_7254_edge.mp4.

## 35. A fair score, torches that get placed, and a guard that does not trust what it never stood on (18-19 Dec night): kept
Score (`bench.py compare`): deaths and fall deaths per hour alive, hits per hour, crystals, land and minutes per cave, each with a 95 % paired
bootstrap interval over caves; * = the interval excludes 0. Rescored, the first guard (34) was not worse: deaths per hour -0.8 [-5.5, +3.7].
Runs are short: 1.6 of 7 minutes on average, because "low life, go home" ends most of them.
The player asked whether torches light for longer in practice. They do (each one lights about 20 tiles of air, for good), but the body placed
0-13 a run: only on flat floor 3 tiles wide, 8 apart, which deep caves hardly have. New (`body.spot`): any empty tile in reach with earth left,
right or below (the game's own rule), 7 tiles from other torches, the one with the most unknown tiles within 8. OLD_LAMP=1 restores the old rule.
Guard fixes (from 34): the model's own ground contact, not the body's lagging flag; "what if this floor is not there?" (forward.look backup)
for floors I never stood on (atlas marks floors I stood on as sure); unknown or unsure below = brake and place a torch; no ban on the first brake.
180 deep caves 7200-7379, the player's kit:

| | old torches | A/A | new torches | new torches + guard |
| --- | --- | --- | --- | --- |
| deaths per hour | 15.7 | 16.4 | 11.2 * | 9.2 |
| fall deaths per hour | 7.6 | 7.9 | 6.3 | 4.4 * |
| hits per hour | 255 | 263 | 175 * | 173 |
| crystals per cave | 0.06 | 0.06 | 0.13 * | 0.09 |
| land per cave (1000 tiles) | 3.09 | 3.05 | 3.74 * | 3.48 |
| minutes per cave | 1.6 | 1.6 | 2.2 * | 2.7 * |

(* against the column to its left.) Light was the missing piece, as the player kept saying: fewer hits, longer life, more land, twice the crystals.
The guard now lowers fall deaths for sure; crystals and land dip within noise. Both kept on. Still to tune: the guard brakes a median 67 times
a cave (40 caves 200+, one 1143); 12 caves died of a fall only with the guard (7238, 7252, 7253, 7261, 7265, 7293, 7304, 7306, 7325, 7331, 7358, 7364).

## 36. The guard brakes once, not hundreds of times; the player's second film (18 Dec, late): kept
Logged every brake in the 10 worst caves: 427-1143 brakes came from 11-39 edges each. The move kept pushing after a brake (carve, bridge, walk)
and the planner came back to the same dark edge by other ways. Now (OLD_TUNE=1 restores): a brake ends the running move (skills.Vetoed),
the edge gets a soft wall on my map (not sure, so my eyes can clear it), and the torch comes into my hand.
180 caves against 35's guard: brakes median 67 -> 4 (max 1143 -> 46), hits per hour 173 -> 144 *, deaths per hour 9.2 -> 8.3 (noise),
fall deaths per hour 4.4 -> 5.7 (noise, but the wrong way): falls are what to look at next. Against no guard: deaths 11.2 -> 8.3 *.
Player's film player_02 (15 min, new world: runs, jumps, then a cave with rails). Whole-picture tracking sees no vertical movement on
the surface (the sky barely moves); the ground band alone does. Top run speed on flat ground 11-12 tiles/s and full jumps 6.0-6.8 tiles
agree with the model (11.25, 6.6). But everything looked slower: lag about .2 s, run-up about 2 s, floaty jumps. The camera keeps the
player centred (checked by eye), so the likely cause is the game itself running slow: the speech listener took 37 % of the processor
(the player felt the lag). chat.py now uses 2 threads (WHISPER_THREADS). Next film: measure the game's frame rate first, voice light.

## 37. Claude 3's kit, misread floors, and sight (19 Dec, night): fall fixes kept for the quiz, the rest switches
180 deep caves 7200-7379 per arm, sword fights (MELEE), code frozen per snapshot (`bench.py freeze`). Key results (* = beyond noise):
- Explore-high (HIGH): fall deaths per hour 4.0 -> 2.7 *. UP alone, FLOW alone: noise. UP+FLOW: land per cave 3.1k -> 3.7k *;
  on the shortsword fresh kit deaths per hour 16.2 -> 11.0 *.
- Fresh kit (15 torches, no rope): deaths 70 -> 95 of 180, hits per hour +24 *. Split: 15 torches with rope 97; 50 torches without rope 65,
  fall deaths 4.0 -> 2.3 * and land +0.6k *. Few torches is the whole danger; the rope was a source of falls.
- A bug: without a mirror, "fleeing" (life < 40 %) was standing still forever. REST (get up at 70 %, a torch in hand) made it worse on the
  shortsword kit (98 -> 126 deaths), and FELT (swing back at bites I cannot see) did not help (126). Both stay off.
- The practice world now lets a torch in hand show enemies, as the game does. Deaths per hour 6.2 -> 9.8 *: seeing far enemies stopped me
  to fight. MOVE (walk on unless one is within 3 tiles, swing on the way within 4.5): land +0.6k *, deaths noise. Off.
- Falls: 25 fall deaths traced. 16 were steps onto a floor patch my eyes misread (the backup check took away only the tiles under my feet);
  7 were jumps, never checked; a few were misread walls that "held" me at an edge in my model. PATCH (take the whole unsure patch away),
  WALL, JUMPS (check at take-off, steer back in the air). PATCH alone: deaths per hour 9.8 -> 6.7 *, falls 3.8 -> 2.5 *.
  All three: deaths per hour 9.8 -> 4.3 *, but runs end early ("nothing new in reach" in 149 of 180 caves, 1.3 minutes instead of 3.1),
  land 2.8k -> 1.3k *, crystals 0.09 -> 0.02 *. Per 1000 tiles explored: 0.18 deaths -> 0.07. A 16-tile patch limit did not fix the early end.
  Claude 3's kit with everything: 98 -> 21 deaths, per 1000 tiles 0.25 -> 0.12.
Kept for the quiz: PATCH WALL JUMPS UP FLOW. The body is careful; when it says "nothing new in reach", I (the planner) light, dig or choose a
far target myself. Next: the planner walks to a far frontier instead of ending (this is what the fall fixes now cost).
