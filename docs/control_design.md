# Control design: from obeying to acting by itself

16 December 2026, after the player's remark: "you are not spontaneous on everything". Step 1 is built, the rest not yet.

## Diagnosis (from the code and tonight's log)

- **Initiative sits in the slowest part.** `player.py` runs 12 times a second, but only for walking, dodging, shooting, potion and
  loot. Everything else begins with a thought of mine. With an empty `todo.txt` it only paces up and down.
- **It stops working when I do anything else.** An order `run SCRIPT` stops seeing, dodging and shooting until the script ends.
  Building and hooking are timed blindly (`A0.85`, then a picture, then a thought).
- **It is blind for the world.** It sees things that move, health and breath. It does not see ground, walls, holes, platforms, ore,
  chests or the time of day. So it climbed over two dirt blocks and once ran into my own shaft.
- **Measured tonight, 21:53 to 22:04:** 22 commands in 696 s. In 38 % of the time no command ran at all; pauses of 6 s (median) up
  to 63 s. Inside the commands I was often waiting or looking, so the real share of idle hands is higher.

A faster loop alone does not fix this. The loop must be allowed to *want* something.

## Design: four layers, all running at the same time

| Layer | Rhythm | Job | Today |
| --- | --- | --- | --- |
| 0 Body | 20 a second | the only program that touches keys; fall, breath, potion, let go when the layers above are silent for 0.3 s | parts in `player.py`, `guard.py`, `parachute.py`; no such watchdog |
| 1 Skills | 10 a second | walk to, climb, hook, dig, lay, chop, open, fight: each looks while it moves, ends with a result (done / blocked by X / danger) | fight and walk only; the rest is blind timing |
| 2 **Instinct** | 4 a second | **chooses the next skill by itself**, see below | missing |
| 3 Planner (me) | 10 s and more | goals, weights, new skills, learning from results; never in the way of layers 0 to 2 | does the work of layer 2 as well |

All layers share **one picture of the world**: ground and holes as a grid of tiles around me, creatures, things lying about,
places I remember, health, bag, time of day. Every layer reads it, only the eyes write it.

### Layer 2, the spontaneous part

Many small wishes compete. Each gives itself a score four times a second; the best one gets the body:

    score = value x chance to succeed / (seconds it takes + 1) - danger      (+ a bonus for what I am doing already, against dithering)

Wishes: survive, fight, fetch loot, open a chest, dig ore I pass, pick a star or herb, light the dark, look behind the next hill
(curiosity), go home at low health, follow the goal of the planner. If nothing is urgent, goal and curiosity win, so it never stands still.
The planner does not give steps. It sets a goal and changes weights: "lenses tonight" means eyes are worth 10, caves 0.

### Upwards: wake me only for surprises

Instinct sends an event when its picture does not fit: no progress for 10 s, health falls faster than expected, something unknown,
goal reached. I plan the next goals *while* it plays, always two ahead.

### Talking

A voice of its own: a nod at once (built tonight), small comments from the events ("ooh, a star!"), and my longer answers when ready.

## Corrections to my earlier notes

`embodied_ai_review.md` called a map of the surroundings "not worth it". That was wrong: most mishaps tonight come from its absence.

## Order of work, each with a test

1. **Ground reader: works on films and by day in the live game** (`terraria/ground.py`, 16 December). Instead of 500 hand-checked tiles: 167,408 tiles checked against
   the world file, all in places it never saw. Day 99.4 %, night 95.6 %, cave 95.5 % right; target was 95 %. 0.18 s per whole picture.
   Live on 17 December, against the world file: day 99.2 % (14 pictures), but **blood moon only 92.7 %, around me 91.1 %** (22 pictures): too weak to
   steer by. The live picture is lighter in the shadows than the films: `ground.live()` corrects that (without it 93.7 % by day). Retrained with
   red and dark copies of the films; film results now day 99.4, night 96.3, cave 94.8 % (cave was 95.5 before).
   Open: a live cave and a normal live night; use in `player.py` (do not shoot through walls, stop before holes); the dark parts of the screen;
   `player.py` forgets where it is at every start and takes the place for home, so its fences are wrong then.
2. **Body with watchdog.** Test: kill the layer above while it runs; all keys are up within 0.5 s.
3. **Closed-loop walk, climb, hook, lay** on the ground reader. Test: home to Frank's house and back ten times without my help.
4. **Instinct** with five wishes: survive, fight, loot, goal, curiosity. Test: 10 minutes without one order from me,
   idle under 10 %, no death, at least three things fetched by itself.
5. More wishes, one at a time. The boss fight becomes one wish with its own skill.

What to measure every session: idle share, time from "visible" to "acted", things passed by and not taken, orders I had to give per
10 minutes (should fall), deaths.

## Limits, honestly

- My own thinking stays at 10 s and more. The design does not make me faster, it takes me out of the fast path.
- Instinct only knows wishes I wrote. Real surprises still wait for me.
- Reading tiles from pictures may fail in the dark or with busy backgrounds. If step 1 misses its test, the rest has to wait.
