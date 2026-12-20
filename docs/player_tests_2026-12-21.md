# Test cases the player runs by hand (offered 21 Dec 2026, 01:40)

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
