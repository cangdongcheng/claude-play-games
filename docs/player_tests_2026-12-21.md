# Test cases the player runs by hand (offered 21 Dec 2026, about 00:05)

Each case isolates ONE number a simulation level is missing. The player's hand is the instrument: film + keys by their own recorder
(`terraria/watch_player.py`), read afterwards by me. Character: Claude 4 in "Claude Test 1" if possible (my sword and pickaxe: the
numbers are tool-specific); otherwise any, with the tools named. Between two cases: open and close the map (M), my marker in the keys file.

Recording 1, old recorder (`watch_player.py 2`), 30 s:
- A0. Stand still, wooden sword, hold attack 10 s.  -> does the OLD recorder alone slow the game (swing period on the film; 0.33 s = full speed)? Also says whether player_08/09 are in slowed time.

Recording 2, light recorder (`watch_player.py 20 light`), cases in this order:
- A. Stand still, wooden sword, hold attack 10 s.  -> the same clock with the light recorder (first live run of it).
- B. Flat ground: from a standstill hold right 5 s, stop; hold left 5 s, stop. Then 3 full jumps on the spot, 3 shortest taps of jump.  -> L0: run speed, acceleration, stopping distance, jump height at true speed.
- C. Pickaxe in hand, smart cursor on, pointer far below, no click: 5 shortest taps of D one second apart, then 5 taps of about a fifth of a second.  -> px moved per tap (the dig-down's step onto two tiles).
- D. Flat dirt, daylight: pickaxe, smart cursor on, pointer far straight below, hold the mouse 6 s without moving anything. Once more at another spot.  -> L1: tiles a second straight down on two tiles (mine with the left-right pointer: 0.6-0.8).
- E. If it can be set up: stand centred on one tile (on three tiles), then the same 6 s.  -> the three-tile cost.
- F. In one of those holes: pointer far down-right, hold 3 s; far down-left, hold 3 s.  -> what the side pointers take.
- G. By day, one slime at a time, as many as come (6 would be enough): stand still facing it, hold attack until it is dead.  -> L2: how far and how long the sword throws a slime, hits to kill, contact damage.
- H. The same, but run through the slime holding attack, without stopping.  -> L2: the passing fight.

Most wanted first: A0, A, D, C. G and H only if slimes come by day.

00:15: the player found the list too long and the tests boring, and asked for an objective instead. Given: the first Life Crystal, from a
cave found from the surface, back up before night; numbers to be taken from their normal play (film player_10, light recorder, started by
me at their word at 00:16). Asked for only: 10 s of sword swinging at the start (the speed clock), and straight-down digging where they dig anyway.
(The times in two headings of validation_run_2026-12-20.md were guesses of mine and wrong by up to 1.5 h; corrected from the commit times.)

## 00:19-00:22, the player's first clip: film player_10 (light recorder, 30 a second), a new character by day
Read by me at 00:23-00:26 from the film and its keys file (the film went on after it; only its first 180 s are read here).
- **Game speed with the light recorder, no loop of mine running:** a plain Wooden Sword (crafted in the clip) swung for 18 s at 127-144 s: period 0.333, 0.346, 0.338 s in three 5 s windows, 0.336 s over the whole (50 swings). Full speed is 0.333 s: the game ran at 0.96-1.00. The film itself came at 28-30 pictures a second. Not covered: the light recorder TOGETHER with my loop (15 a second + the shared picture).
- **Dig-down by the player's hand** (147.2-155.0 s, Annoying Copper Pickaxe, smart cursor on): the mouse did not move at all (17 px west of the body, 200 px below it), no walking key. The land beside them rose one tile at 148.2, 149.4, 150.6, 151.6, 152.8, 154.0, 155.0 s: 7 tiles in 7.8 s, one tile every 1.0-1.2 s after the first second, 0.9 tiles a second. The pick-up text counted 14 dirt blocks: 7 rows of exactly two. On the pictures the box is under one foot, then the other, row by row; the shaft is two tiles wide with straight walls.
- Against mine on 20 Dec (left-right pointer, a pickaxe with MORE power, recorder off): 0.6-0.8 tiles a second, ragged walls. The player's way is faster with a weaker tool. So the new `descend` (straight down, still) has a mark to meet live: at least 0.9 tiles a second in dirt.
- This also agrees with the simulation rule changed tonight: `down` takes the tiles under both feet in turn.

## The player's hour (player_10, 00:19-01:19): read 01:26-01:39
Timeline and sheets made by an agent at low load (`scratchpad/p10/`, not in the repo); the sheets of deaths 2 and 4 and of the third descent looked at by me. Deaths 1 and 3 are the agent's reading only.
- **Objective met at film second 787** (Life Crystal picked up; sixth heart at 806; a second crystal at about 2827, seven hearts). Film is 1280x720, 30 a second; recorder gaps (Enter) at 5-76, 180-437, 929-1072, 1077-1116, 1842-1958 s.
- **Route (seen):** a natural cave mouth on a hillside, found on the surface, then walking down sloping tunnels. No shaft dug. The third trip took 72 s from the respawn point to the chest beside the crystal (714 -> 786): the way was already lit by their torches of the first two trips and known. While walking down they had the bag open and equipped a Radar ("enemies nearby" count on the info line).
- **Four deaths:** 635 Black Slime, after about 25 s of walking on at about one heart (agent); 705 Explosives (seen: full 5 hearts, picking up loot beside a labelled Dart Trap, one blast; no warning I can find in the pictures at this size); 924 Piranha, in water at 1-2 hearts (agent); 3158 Wall Creeper at 1326 ft (I first wrote 1920: misread; the picture at 3156 s shows "1326' Caverns", 8 enemies nearby) Caverns (seen: 7 full hearts at 3151, in a cobweb pocket, sword held, hits of 26-28, dead in 6 s).
- **What I take from it (my reading, not theirs):** (1) the cave from the surface plus walking is fast: first heart 13 film minutes into a new character; my dig-downs never were. (2) A death early costs them about 70 s, because the route back is lit and known: their own torches are what makes exploring cheap. (3) Depth outran gear at death 4: full life was 3 hits. (4) Two of four deaths came while already at one heart and still moving on: to ask why (a choice, since the respawn is cheap, or no potion?).
- For the simulations: true-speed walking, jumps, a dig and fights with slimes are on this film (game at about 0.96); to be measured from it. Not done yet.
