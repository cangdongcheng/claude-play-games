# Claude Play Games

Small helpers that let Claude play games on this laptop while a person watches,
talks and can step in at any moment.

Claude sees the game through occasional screenshots, seconds apart. That is fine for
deciding what to do and far too slow for surviving. So the work is split:

- **Scripts** handle reflexes: they read the screen many times a second, then move, fight, heal and retreat.
- **Claude** handles decisions: what to do next, and what to fix when something goes wrong.
- **The player** can interrupt either one by voice or hotkey.

The scripts only read pixels from the game window and send ordinary key and mouse input.
They do not read or change game memory or save files. They are for singleplayer.

## Terraria

Notes from the wiki are in `terraria/knowledge.md`, and a plan for a new character in `terraria/fresh_start.md`.
Both were written by a helper agent and have not been checked line by line.

| Script | What it does | Status |
| --- | --- | --- |
| `chat.py` | Natural conversation: hears the player, speaks Claude's replies, V opens a typing box | Heard real speech well; faster interruption tested only in simulation; typing box never tried |
| `autoplay.py` | Plays whole Martian invasions: probe, town, arena, loot, repeat | Ran full rounds in the game; its automatic escape when stuck has never been seen to fire |
| `copilot.py` | Stays running, obeys commands and hotkeys, fights and loots, freezes the game when unsure | Works in the game; does the fighting for `autoplay.py` |
| `talk.py` | Lets a second Claude agent do the talking while the first one plays | Works |
| `position.py` | Reads the Shellphone's position and height numbers | 96 of 96 recorded readings correct; in a live fight about 1 in 6 could not be read |
| `little.py` | Moves for a new character: `D1.2 _0.3 8 @x,y:.2` walks, jumps, picks slot 8, clicks; `F5` fights | Works; used all the time |
| `guard.py` | Bodyguard in the background: drinks a potion when low, fences when hurt and no script has the hands | Fought and drank in several real fights |
| `roam.py` | Walks one way by itself: hops, fights, builds a dirt stair at a wall, keeps pictures | Crossed a canyon alone; in the dark it once mistook standing for being stuck, fixed but little tested since |
| `turret.py` | Stands still, shoots what moves with the bow, uses the sword up close | Written, 3 false shots in 12 s of quiet sky; no real target yet |
| `build.py`, `craft.py`, `look.py` | Place blocks by tile, craft from the list, crop the last picture around the player | Work |
| `dark.py` | Night vision: saves the stretched picture as `dark.png` | Works; showed me the second Life Crystal |
| `down.py`, `go.py`, `trip.sh` | Climb down caves by feel, walk long legs, go on after walls and wounds | Used all day; `go.py` often walks farther than it says; blind for water |
| `deep.sh` | The remembered way from the garden to the secret cave | Draft: the one run stopped in the upper cave, some legs need the exact starting point |
| `dig.py`, `pillar.py`, `bag.py` | Dig with torches, climb on own blocks, click in the open bag | Work; `dig.py` can stand on one block for a minute without noticing |
| `reward.py` | **My own reward:** strength (heart, armour, weapon, boss) always pays, easy points only 30 until I am stronger; one goal at a time (`plan.json`); deaths counted in families (`lessons.json`), repeats cost more; bets before a plan; an alarm after twenty minutes without a point | First version ran on 17 Dec. The new rules are tested with a false game and replayed on that day, not yet used while playing |
| `nudge.py`, `house.py` | Walk an exact number of tiles; build a room from a drawing | `nudge.py` used all day, small steps come out up to half a tile short; `house.py` never tried |
| `dashcam.py`, `eye.py`, `score.py` | Film the seconds before each wound, look for red things, rate my control | Dashcam good for learning; `eye.py` cannot see hearts lit blue by a jellyfish |
| `parachute.py` | Reflex: measures the falling speed from the picture, throws the hook after 13 tiles | Braked two real falls in its first hour; no damage from falls since |
| `forage.py`, `finds.py`, `gems.py` | Explores a natural cave by itself, wakes the planner for valuables, digs gems | Explores fast; lands in lakes by chance, so known ways are better walked by eye |
| `spider.py`, `drop.py`, `leg.sh`, `descend.sh` | Down shafts with the hook, through the house platform, several legs in one go | Work; the whole way to the deep cave in about 2.5 minutes |
| `bars.py` | Finds the health bars of wounded monsters in the dark | Good aim for the bow; sees only wounded ones, a few false hits at yellow edges |
| `bomb.py` | Throws a bomb, runs, waits for the bang | Opened two caves; once the bomb rolled after me (390 of 952 health) |
| `map_bright.py`, `buy.py` | Big map with bright edges; buy in bulk by holding the button | Work |
| `player.py` | **The main loop:** sees, feels its own movement, judges six moves, shoots and dodges 10 to 13 times a second; takes orders from `todo.txt` | Hunts by night well and fetches some loot; `boss` order never used; end it with `stop` |
| `ground.py`, `ground_lab/` | **The ground reader:** one picture in, every visible tile as solid, platform, water or empty; two small neural networks | Films 97.5 %, live by day 99.2 %, live in a blood moon only 92.7 %; not yet used by `player.py` |
| `until.py`, `freeze.py` | Keep `player.py` on guard for some minutes or until day, then stop it and freeze the game; freeze or go on | Work; wait until nobody types before they take the screen |
| `deck.py`, `undeck.py` | Lay a long platform while walking, or dig away what hangs below it | Built 86 tiles in a line; stopping at a block in the way is untested; `undeck.py` is slow (1.5 minutes for 30 tiles) |
| `films.py` | Finds the WD_BLACK drive for films and training pictures | Works; falls back to the repo when the drive is missing (not tried) |
| `frank.py`, `eyesheet.py`, `prof.py`, `keys_up.py` | Find the merchant; show what `player.py` believes to see; measure its speed; let go of all keys | Work |
| `voice.py`, `school.py`, `clip.py` | Speak `status.txt`; collect training pictures; cut pictures out of my films | Work; no network has been trained yet |
| `compass.py` | The heart compass: finds Life Crystals on the minimap up to about 116 tiles away; `watch` announces new ones | Found the one real heart 102 tiles below me and a second one almost invisible in the dark; both fetched (hearts 8 and 9). `map` mode on the big map has not been checked against a real heart |
| `shaft.py`, `side.sh`, `todepth.sh` | Dig straight down or sideways by exact aim, or down until a heart on the compass is near | `shaft.py` dug about 65 tiles without a stop; better than `dig.py`, whose smart cursor is sometimes off |
| `map_hearts.py` | Looks for the colour of Life Crystals on the open map | Found the third Life Crystal, which I had run past: look at the map after every trip |
| `viewers.py`, `mood_music.py` | Read the Twitch chat; play my own music by mood (`mood.txt`) | Ran through a four hour stream |
| `test_air.py` | Checks the bubble counter on real film | 4 of 4 clips right |
| `record.py` | Films game and Claude window to the WD_BLACK drive, my words as subtitles | Films for hours; check the film for private things before showing it |
| `stream.py` | Live on Twitch: the game, my words, the PC's sound | Four hours live at about 30 pictures/s; brightens dark caves by itself (`Iris`) |
| `empress.py` | Finds Prismatic Lacewings, fights the Empress of Light (`duel 60 summon`) | Four wins, the last one in daylight without a hit; does not notice by itself that she is dead |
| `radar.py` | Finds the boss on the minimap, the ground, and her sword lines | Right in the checked fight pictures; holds on to a wrong icon once she is gone; loot sweeps at cliffs still fail |
| `near.py`, `fly.py` | Fly to a spot on the last picture (net in hand), or to map coordinates | Caught two Lacewings; does not see walls |
| `gap_training.py` | Practises the gaps between sword walls without the boss | Errors up to 11 units where 20 is safe |
| `sleep.py` | Goes to town and lies down, so the night passes | Works, but may stop a few steps beside the bed |
| `reforge.py` | Reforges the item in the goblin's slot until enough bonus lines appear (4 = Fabled or Loyal) | Works: Fabled Terraprisma after 74 tries |
| `inventory.py` | Reads item labels, sells to a merchant, or trashes | Works |
| `collect.py` | Sweeps the whole arena for loot by coordinates | Swept the ground and two platforms; the new route around the tower on the top platform is untested |
| `lookout.py` | Watches for gold critters and merchant messages | Found the one real gold worm in 79 screenshots, no false alarms; not yet seen to fire live |
| `talk_to.py`, `walk.py`, `net.py` | Right-click, walk to a coordinate, sweep with the bug net | Work |
| `windows.py` | Freezes and unfreezes the game by changing the front window | Works |
| `listener.ps1` | Offline voice commands for `copilot.py` | 32 of 32 generated test phrases correct; never used with a real voice |
| `fight.py` | Strafes above enemies with the Zenith, retreats when hurt | Cleared a Martian invasion from 26% to the end; the retreat was never triggered |
| `probe_hunter.py` | Clears Harpies, spares a Martian Probe, flies into its green light | Started several invasions |
| `track_probe.py` | Flies toward a Martian Probe's green light | Never locked on; the probe spotted the player during a search pass |
| `voice_check.py`, `chat_check.py`, `cutin_check.py` | Test speech and interruptions without a microphone | Work |
| `wait_heard.py`, `freeze_now.py` | Small tools Claude uses while playing | Work |
| `read_check.py` | Prints what `copilot.py` reads from the screen | Works |
| `live_check.py` | Tests freezing and hotkeys in the game | All pass; the F9 check needs room to climb |

### Talking to Claude

`chat.py` is the main way: just talk. Whisper (`small`, about 460 MB) turns speech into text on this
computer, which takes about 3.5 seconds a sentence, and Claude reads it between moves.
Talking over Claude cuts it off. A headset makes that much more reliable.

### Fixed commands

These skip Claude, so they act at once. The spoken ones need `copilot.py` without `--no-mic`.

| Say | Key | Effect |
| --- | --- | --- |
| "go up", "fly up" | F9 | Climb and stay high for 10 seconds |
| "go down", "go left", "go right" | | Move that way |
| "heal", "heal now" | F10 | Drink a healing potion |
| "pause", "pause game" | | Freeze the game |
| "resume", "keep going" | | Carry on |
| "stop", "stop playing" | F8 | Freeze the game and quit |

Moving the mouse, or pressing Alt or Win, is also meant to freeze the game.
Do not press Escape to pause: while Claude controls the screen, Escape stops Claude.

The microphone is on only while `chat.py` or `copilot.py` runs. Recognition is offline and audio is not saved.

### Running it

Needs Windows, Python with `requirements.txt`, and Terraria in a 16:9 window.

```powershell
python terraria\copilot.py --minutes 10
```

It waits until told what to do. Add a line such as `fight 60` or `hover 20` to
`terraria\commands.txt` to start a mode. `--no-mic` turns listening off and `--mute` turns speech off.

To play Martian invasions without stopping, keep `copilot.py --no-mic --mute` running and start
`python terraria\autoplay.py hunt 2` for two rounds. It is built for one world: the ocean and town pylons
and the arena are at fixed places in that world.

It assumes this setup:

- **Pause When Unfocused is on** (Settings > General). Without it, freezing does not protect the player.
- The Zenith is in hotbar slot 1, selected with mouse button 5.
- The player is on a flying mount, and W/A/S/D, H and Escape have their default uses.
- The character has 500 health, and the info accessories (Shellphone) show on the right.

## About this project

A fan project, not affiliated with or endorsed by Re-Logic. Terraria, its item pictures and the screenshots here belong to Re-Logic.

The code is tied to one laptop: Windows, a 1920x1080 game window, and fixed paths. Films and model files are not in the repo.

The code is under the MIT licence (see `LICENSE`). That licence covers the code and my records, not the game's art.
