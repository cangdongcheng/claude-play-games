# Retired scripts

Moved here on 19 Dec 2026 (system review, plan step 6). They belong to earlier play: the Martian invasions and the Empress of Light
(the first character, with flight, a mount and the Shellphone), and the first "Claude" in The Jittery Fort (forager, compass, old
town walks). Nothing current imports or runs them. A script found to have no current use was moved, not deleted.

They no longer run from this folder, because their imports (`terra_io`, `windows`, ...) live one folder up. To use one again,
move it back with `git mv terraria/retired/NAME.py terraria/`. Many use `autoplay.h` and `autoplay.front()`; the current way is
`gamepad.hwnd()` and `gamepad.front()`.

| File | What it did |
| --- | --- |
| `autoplay.py` | Play whole Martian invasions without stopping: town, arena fight, loot, ocean, probe, repeat. |
| `bomb.py` | Throw one bomb and run:  bomb.py THROW_X THROW_Y A/D [seconds to run, 1.7]      bombs in slot 9 |
| `chase.py` | Catch a butterfly with the golden net: follow it many times a second and brake in time. |
| `collect.py` | Pick up everything in the arena: fly along the ground and each platform, end to end. |
| `compass.py` | The heart compass:  compass.py [watch/map]     Life Crystals on the minimap: how many tiles right and down from me |
| `dig.py` | The mole:  dig.py up/down/left/right SECONDS     pickaxe in slot 2, torches in slot 8 |
| `down.py` | Climb down a cave by feel:  down.py A D A ...      for each letter: walk that way until we fall, then wait for the landing |
| `east.py` | Walk or fly along the town to a place EAST feet from the centre: east.py 200 |
| `empress.py` | The Empress of Light: find her butterfly over the Hallow, then dodge, record and fight her. |
| `eye.py` | The third eye:  eye.py     looks at the whole picture every second and writes down what is worth a visit |
| `eyesheet.py` | The last nine things player.py believed to see, on one sheet: roll.png |
| `fly.py` | Fly through a list of places, braking before each: fly.py WEST HEIGHT [WEST HEIGHT ...]. Says where it got stuck. |
| `forage.py` | The forager:  forage.py SECONDS [A/D] [gems] [deep] [known]     explores a natural cave downwards without the planner |
| `gap_training.py` | Train the gap dance in an empty sky: imaginary sword walls, real flying. Prints how far from the middle of the gap |
| `gems.py` | The gem reflex:  gems.py SECONDS [blue/purple/green/red/yellow]  [look]     pickaxe in slot 2 |
| `greet.py` | Right-click points until a conversation opens.   greet.py X,Y [X,Y ...] |
| `lines_test.py` | Print what radar.lines() sees on every film picture between two times: lines_test.py FOLDER FROM TO |
| `live_check.py` | Live test in hover mode (never attacks): freeze, unfreeze, F9, mouse nudge, F8. |
| `lookout.py` | Watch for things a player would stop for, and say so at once: lookout.py MINUTES |
| `mine.py` | Mine chosen tiles from where I stand:  mine.py X0,Y0 COL,ROW [COL,ROW ...]     pickaxe in slot 2 |
| `moves_show.py` | Print the last filmed fight's path: moves_show.py [every N rows] |
| `narrator.py` | The commentator:  narrator.py [MINUTES]     talks about what player.py really does, at once, while I think. |
| `near.py` | Fly straight to a spot seen on butterfly.png and swing the net there, then freeze and take a new picture. |
| `net.py` | Sweep the ground with the bug net (slot 9): net.py "D4 A8 D4" walks right 4 s, left 8 s, right 4 s. |
| `panorama.py` | Panorama:  panorama.py [PICTURES] [SECONDS]    strips of the land around me while the fighter walks, one below the other |
| `pickup.py` | Skim the ground and pick up what lies there, without falling into holes: pickup.py WEST [WEST ...] |
| `probe_search.py` | Fly a search pattern without attacking until the rare creature line lights up, then hold still. |
| `prof.py` | How long each part of one look of player.py takes:  prof.py |
| `radar.py` | Where is the boss, and where is the ground? Read from the minimap, which shows both at all times. |
| `read_check.py` | Print what the helper currently reads from the screen. Sends no input. |
| `reforge.py` | Reforge the item in the goblin's slot until its label shows enough bonus lines. |
| `review.py` | How well did I play?  review.py [MINUTES]     numbers of the last minutes out of player.log, one line added to review.txt |
| `school.py` | The school book:  school.py [MINUTES]     examples for a small neural network that may one day steer me |
| `scout.py` | Fly along a line of points and keep a picture at each: scout.py WEST,HEIGHT WEST,HEIGHT ...  -> scout.png |
| `shot.py` | Save the game picture as now.png, plus the invasion bar enlarged below it. |
| `sleep.py` | Go to town and lie down in the bed, so time runs about five times faster. |
| `spider.py` | Down a deep shaft without a scratch:  spider.py TIMES [A/D] [seconds of each fall, 1.5] |
| `step.py` | Do a few plain key presses in the game, then save a picture. Usage: step.py "R.1 D.8 W4" (key + seconds) |
| `test_air.py` | Does air() count the bubbles in my own dashcam film? The expected numbers were read off the pictures. |
| `track_probe.py` | Fly under a Martian Probe's green light and stay there. Never clicks. |
| `undeck.py` | Walk along a platform and dig away what hangs one to ROWS tiles under it:  undeck.py A/D TILES ROWS   (pickaxe in slot 2) |
| `visit.py` | Go to the merchant in town and open his shop: pylon, hop onto the shelf, right-click until it opens. |
| `walk.py` | Walk to X feet east of the centre (town side of the world): walk.py 64 |
| `watch.py` | Watch a running fight: return early on a new wish, a freeze, or low health. Usage: watch.py SECONDS |
| `watch_test.py` |  |
| `deep.sh` | The remembered way from the garden beside house 1 (right bank of the pond) down to the secret cave. DRAFT: the first run ended in the upper cave. |
| `descend.sh` | From the bed down to the ledge over the deep shaft, in one go: descend.sh      stops when I am badly hurt or back home |
| `leg.sh` | One leg after the other until I am hurt, taken home or did not get on:  leg.sh "forage.py 14 D known" "little.py ..." |
| `todepth.sh` | todepth.sh LEFT SECONDS    dig down until the lowest heart on the compass is only LEFT tiles below me (short bites near the end) |


## 20 Dec 2026: the subtraction (one live path)

The user agreed: ONE path to the keys (`core/live.py`), one loop, a handful of verbs; everything else retired, not wrapped.
Moved here: every script that could send input to the game and is not in the import closure of the kept roots (`gamepad.py`,
`terra_io.py`, `windows.py`, `core/live.py`, the recorders, `deathwatch.py`, `freeze.py`, `limbs/menu_click.py`, the user's page
servers and exporters, the offline `core/` tools). Sub-folders kept (`retired/limbs/...`). `gamepad.py` now refuses input from any
program but `core/live.py`, `limbs/menu_click.py` and `freeze.py`, so these would not run even if moved back.

Retired in place (uncommitted changes that are not ours; still imported as libraries by `limbs/game.py` and `core/live.py`):
**do not run** `limbs/day.py`, `limbs/atlas.py`, `rewards.txt`, `limbs/items/*`.

| File | What it was |
| --- | --- |
| `bag.py` | Clicks inside the open bag (the game stands still then): bag.py 112,422*2 247,34 r246,34 |
| `build.py` | Place things on tiles with the selected slot: build.py SLOT X0,Y0 COL,ROW [COL,ROW ...] |
| `buy.py` | With a shop open: hold the right button on a ware, it buys faster and faster (1 s about 10, 2 s about 60, 6 s 3765 arrows!): buy.py X Y SECONDS SLOT_X SLOT_Y |
| `chat.py` | Chat with Claude while it plays: just talk, or press V in the game and type. |
| `chat_check.py` | Check chat.py's speech recognition on Windows' own voices. No microphone, no game. |
| `craft.py` | With the bag and the big crafting window open: craft.py RECIPE_X,Y*TIMES>SLOT [...] SLOT is ROW,COLUMN |
| `cutin_check.py` | Simulate the player talking over Claude, at several loudness ratios. No microphone, no sound. |
| `dark.py` | Night vision: dark.py the whole game picture with its darkest values stretched, saved as dark.png, and dark red spots listed |
| `dashcam.py` | The dashcam: dashcam.py keeps the last 4 seconds in memory and saves them whenever I get hurt |
| `deck.py` | Build a long platform while walking on it: deck.py A/D TILES SLOT (about two tiles a second) |
| `drop.py` | Get through a narrow hole or platform in the floor: drop.py A/D [seconds down] |
| `fight.py` | Strafe above the Martians with the Zenith; retreat upward when hurt. |
| `go.py` | The legs: go.py A/D TILES [bridge] walk that many tiles as one smooth move |
| `guard.py` | The bodyguard: runs all the time and keeps little Claude alive while Claude thinks. guard.py [taxi] |
| `house.py` | Build a whole drawing in one go: house.py PLAN.txt X0 [check] |
| `inventory.py` | Read or clean the open inventory. Slots are ROW,COLUMN counted from 1. |
| `labels.py` | Hover over places in an open chest or bag and paste all the name tags into labels.png: labels.py X Y [X Y ...] |
| `limbs/box.py` | box.py [SLOT] wall the player in with blocks in about 2 s: two walls 3 high and a roof (dirt, slot 6 by default). Made after deaths 49, 50, 58-60: respawning at |
| `limbs/check.py` | check.py [quick/full] one check of everything that runs without the game, before each commit (system review, 19 Dec). |
| `limbs/chop.py` | chop.py a/d TREES fell the next TREES trees on one side: find trunks by their bark, walk to the nearest, chop at its foot with the axe. Daylight forest only. St |
| `limbs/click_test.py` | click_test.py find why my mouse clicks are sometimes ignored (analysis_2026-12-18.md, section 5). RUN ONLY BY DAY, IN A SAFE PLACE, with the pickaxe on the bar, |
| `limbs/danger_sim.py` | danger_sim.py SENSOR CLIPS [KINDS] a swarm of simulated attacks on real backgrounds (docs/danger_design.md) |
| `limbs/dig_at.py` | dig_at.py [a/d SECONDS] X,Y [X,Y ...] walk a little (optional), then break what is at each frame point with the pickaxe. For tombstones: they turn home into a g |
| `limbs/dig_down.py` | dig_down.py TILES dig a 2-wide shaft straight down under the player, with a reflex. Before every tile: if life fell since the last look, swing the sword (slot 1 |
| `limbs/dig_side.py` | dig_side.py a/d TILES [HOLD] dig a 3-high tunnel sideways and walk into it (18 Dec: to reach a sparkle in the rock). Each step: mine the three tiles in front (f |
| `limbs/duel.py` | duel.py [FAR_TILES] [BUDGET]: kill what comes near with the sword, one at a time. |
| `limbs/feel_film.py` | feel_film.py FILM FROM SECONDS my sense of movement on a film, old (look on look, whole points) and new (key picture), against the truth: every picture laid at  |
| `limbs/feel_live.py` | feel_live.py SECONDS [OLD_PLAYER_PY] live, presses nothing: my sense of movement (new, and old if given) against the truth, every picture laid at full size on t |
| `limbs/feel_look.py` | feel_look.py SECONDS no keys: prints what my sense of movement says, 5 times a second. To find out why my place stays at 0 live. |
| `limbs/films_test.py` | films_test.py FILM FROM SECONDS my new eyes on an old film: does the map I build agree with itself and with my feet? Presses nothing. |
| `limbs/guard_radar.py` | guard_radar.py now one line: life in real points, enemies on the radar, selected slot guard_radar.py MINUTES watch 5 times a second and FREEZE the game (windows |
| `limbs/hold.py` | hold.py SECONDS stand here and let only the reflexes act (fall, breath, life, fight): for waiting out a night at home. No skill, no walking. |
| `limbs/light.py` | light.py how much of the view I can actually read, and a stretched picture of it. python light.py [PICTURE_OUT] |
| `limbs/live_look.py` | live_look.py the real camera, no key: how fast do I look, and does every eye give an answer? |
| `limbs/place_live.py` | place_live.py SECONDS live, presses nothing: my whole sense of place (movement + minimap + ground readings, game.py) against the truth, every picture laid at fu |
| `limbs/plan_check.py` | plan_check.py: the planner's clock (the player, 19 Dec: "you need to improve planner also with time constraint"). Prints the time of day and the real seconds of |
| `limbs/play.py` | One order, carried out by the body. The brain gives it, then talks; the body says when it is done or needs the brain. |
| `limbs/play_test.py` | play_test.py the whole chain without the game: order -> body -> skills -> Game(film) -> keys on paper; and the same order in the practice world |
| `limbs/sentinel.py` | sentinel.py MINUTES watches while I act by hand (crafting, placing, clicking menus), and fights when an enemy comes. |
| `limbs/shaft.py` | shaft.py ROWS [BUDGET]: dig straight down ROWS rows, 2 wide (I am wider than one tile). |
| `limbs/skill.py` | skill.py: what every skill shares since the player's rule of 19 Dec (after quiz 3's first night): |
| `limbs/stride.py` | stride.py mirror / stride.py a/d SECONDS the brain travels: mirror home, or walk one way with a jump every 0.4 s (over steps and small foes). Stops early below  |
| `limbs/swing.py` | swing.py SECONDS blind fighter for nights: sword (slot 1) swinging, facing the side the life loss came from. Swings left and right in turns; when life drops it  |
| `limbs/torch.py` | torch.py [SLOT] place one torch where it lights the most dark, and SAY whether it worked. UNTESTED live (written 18 Dec evening, no play allowed). Test by day f |
| `limbs/tree.py` | tree.py X [CHOP_BUDGET]: fell the tree whose trunk stands at real-pixel X of the last picture. |
| `limbs/trek.py` | trek.py west/east MINUTES: walk one way, plainly, to find a big cave (the player, 20 Dec: "keep walking towards either end until you find a very big cave. Then  |
| `limbs/tunnel.py` | tunnel.py a/d COLUMNS [TORCHES_IN_BAG=15] [EVERY=8] dig a 3-high tunnel sideways, leave a torch trail, and stop at a light leak. |
| `limbs/use_at.py` | use_at.py SLOT [a/d SECONDS] X,Y[:HOLD] ... pick a hotbar slot by the wheel (checked lit), optionally walk, then hold use at frame points. For chopping and mini |
| `limbs/walk_to.py` | walk_to.py X: walk to real-pixel X of the last picture (a place in the world, followed with Feel), jumping when stuck. One objective: getting there. Budget 1 s  |
| `little.py` | Hands for a new character: no compass, no mount, 100 health. Runs small moves in order, then saves now.png. |
| `map_drag.py` | With the big map open: drag it by DX DY, zoom by CLICKS, point at X Y, save map.png. |
| `nudge.py` | Walk exactly that far: nudge.py TILES (+1.3 right, -0.8 left; up to about twelve tiles, on flat ground) |
| `parachute.py` | The parachute reflex: runs all the time and throws the hook when I fall too deep. parachute.py [dry] |
| `pillar.py` | Climb straight up on blocks placed under the own feet: pillar.py SLOT TILES |
| `record.py` | Film the game, with the Claude window beside it, to the WD_BLACK drive (films.py), NAME_01.mkv, _02 ... and my commentary as .srt subtitles. |
| `roam.py` | Walk across the land, hop over what blocks the way, swing the sword: roam.py A/D [seconds] [quiet] |
| `rope.py` | Let a rope down into a shaft: rope.py X,Y SECONDS [SLOT] X,Y = screen place of its upper end (1456 wide), in reach |
| `say_lines.py` | Speak several short lines, so a cut-in loses little, then listen. Usage: say_lines.py SECONDS LINE [LINE ...] |
| `sentry.py` | sentry.py MINUTES a fast guard beside my hand moves (18 Dec, deaths 44 and 46: slimes hit me for minutes between my slow moves). Ten times a second it reads the |
| `shaft.py` | A shaft straight down without the smart cursor: shaft.py SECONDS pickaxe in slot 2 |
| `shift_click.py` | Shift + click in an open shop or chest: shift_click.py X,Y[*TIMES] ... moves, sells or buys without carrying it on the pointer. Saves the bag's picture. |
| `shot_small.py` | now.png: the whole game picture, 1092 wide (x 1.333 = reference coordinates). |
| `side.sh` | side.sh A/D COLUMNS tunnel sideways by exact aim, three tiles high, a step after every column |
| `take.py` | Take N of a stack in an open chest and put them in a free bag slot: take.py X Y N BAGX BAGY [more fives] |
| `talk.py` | Say something, then show what is new from the player and from the game, waiting if nothing is yet. |
| `talk_to.py` | Right-click at X Y (reference coordinates): talk to a villager or open a chest, within reach. |
| `trip.sh` | (no description) |
| `turret.py` | Stand still and shoot whatever moves: turret.py [seconds] [sword] [low] weapon.txt says which slot shoots; a sword in slot 1 |
| `until.py` | Keep player.py on guard until something happens, then stop it and freeze the game: until.py day/MINUTES [most minutes] Prints the deaths. The game never runs wi |
| `voice.py` | The small voice: voice.py MINUTES says every new line of status.txt aloud, the newest first when they pile up (no thinking needed) |
| `wait_heard.py` | Wait until the player says something new, then print it. Usage: wait_heard.py LINES_SEEN SECONDS |
