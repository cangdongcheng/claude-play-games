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
