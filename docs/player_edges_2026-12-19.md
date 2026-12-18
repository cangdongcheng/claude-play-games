# How the player handles edges and caves (19 Dec, 00:06-00:17, film player_05, spoken while playing)

New world, new character: 100 life, copper shortsword. The player narrated each choice; these are their rules, in my words.

## Edges
- **Light first, even when it looks safe.** Two torches at the first edge, then jump only because "I can see the bottom".
- **A drop is one way: explore the high paths first, go down last.** At a deep edge: "be careful not to just jump to the very bottom,
  I want to see if there is a way above first". Down only after the high ways turned out to be dead ends.
- **How dangerous an edge is depends on what I carry.** "Too dangerous for us at this moment: 100 health and only a copper sword."
- **Water is a barrier, not only a soft landing.** Turned back rather than cross water; dug a few rounds sideways instead,
  because "very likely we will have other caves". Ice water below a dark drop was judged safe to land in.
- **Glowing things in the dark are hints** (00:29): jellyfish glow shows water and often (not always) a bigger cave beyond, even unlit: an indicator, not a promise; read it from afar, then decide (here: not worth it with this gear).
- **Wait a moment before jumping** into a half-dark space, so what lives there shows itself.
- **Three-tile-high spots catch you** (00:20, shown): the body is about three tiles tall, so a step or ceiling at that height snags a jump; dig it wider, or better, place a platform before reaching it so the snag never happens.
- **Sand falls** (00:31): digging under sand brings it down on you and can suffocate you. Never dig straight up or stand under sand; dig it from the side.
- **Dig diagonally** to open a bigger way (a stair that can be walked back up).
- **A cave that is not open or deep is not worth time**: leave it and look for a bigger one.
- **A cave close to one already explored is likely the same system or a dead end** (00:19): skip it, go further for new ground.

## Fights
- **Pull one at a time**: crossing the desert, aggroed only the first of two vultures, "to avoid fighting two together".
- **Skip fights that gain nothing** (a slime off the path is "a waste of time").
- **A fight that cannot be avoided: start it yourself**, and wait to adjust the angle before striking.
- **Let them walk into the blade (00:28):** stand still in a good spot with auto swing on and let enemies come onto the sword, instead of chasing them. Works on simple enemies (slimes, zombies); small position adjustments matter a lot (00:35).
- Auto swing: hold the button. A better weapon early matters; the copper sword makes easy fights long.
- **Out of torches (00:36):** craft platforms back into wood (no loss) and make torches with gel; carry far more torches than seems needed.
- **Cheap early gear (00:21):** cactus in the desert makes early armour and a big-swing cactus sword; a pyramid, if there is one, has good loot.

## Other
- Chests: normally always loot them in early game (skipped today only because this was edge data).
- Minecart rails (player_02) are free fast travel even in a new world.
- Ice is slippery: braking changes; the movement model should expect it on ice.

## What this means for my guard (body.edge) and planner
- The guard prices only fall damage. It should also price what waits below (unknown + water + enemies on the radar) against
  my life and weapon.
- The planner should prefer routes that keep height until the high side is explored (a drop removes options).
- "Light, then look, then jump" is what the guard now does; the player confirms the order.

## Lag (player_03_load.csv)
The graphics chip ran at 74 % with Terraria alone (53 %), the recorder (15 %) and the desktop (14 %); it hit 97-99 % exactly when
the player spoke, because the speech model's processor load takes power from the shared graphics. Timings in films with talk are
unreliable; heights and top speeds are fine.
- **Building (00:18, spoken):** smart cursor also places ladders/platforms quickly the same way.
- **Digging (00:17, spoken):** with smart cursor (Shift) the pickaxe digs where the mouse points: point in the direction to go, hold use and the direction key together: it digs and walks in one motion. No aiming at single tiles.
