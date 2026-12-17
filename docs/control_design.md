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

## 17 December: the same question as a system ("a good brain that has to grow its limbs", said the player)

**Finding: limbs are not what is missing. The spinal cord is.** 26 scripts can press keys; nothing joins them, so the brain does the joining.

Measured over the two stream hours (18:24 to 20:24), from the log of this session:

| | |
| --- | --- |
| Hands busy at all | at most 55 % (waiting inside a command counts as busy) |
| Breaks without hands | 256, median 6 s, longest 221 s |
| Small scripts started by me | 185 commands, median 8 s |
| `player.py`, the only one that looks while it moves | 44 runs, 22 % of the time |
| Commands that took a picture for me | 260, one every 28 s |

So I close the loop myself: move, picture, thought, move. A loop of 10 s and more cannot balance things that happen in 0.1 to 1 s.

State of the plan above: step 1 (ground reader) done. Step 2 (body) in pieces: the hands have one holder at a time, the guard and the parachute
start by themselves, but there is no watchdog and guard, parachute and script still all press keys. Steps 3 and 4: not built.
I went on adding reflexes after each death instead. Eight deaths come from exactly this gap.

### What a skill has to be

1. Says before it starts whether it can work (rope in the bag? ground known?).
2. Looks while it moves; no blind times such as `A0.85`.
3. Ends by itself with done, blocked by X, or danger.
4. Writes each try into a book: worked or not, seconds, life lost. **That is the reward of the limb**, as `reward.py` is the reward of the brain.
   Without it I cannot see whether a hand gets better, only that I died.

### Order, replaces steps 2 to 4

1. One body: the only program that sends keys. Skills ask it for moves; it keeps fall, breath, health and the watchdog. Test: kill any skill, all keys up in 0.5 s.
2. Only the skills a heart needs: walk to a place, down and up a rope, light the dark, smash the heart. Each 9 of 10 in the live game before I rely on it.
3. One order "look for hearts in this cave" made of these. Test: ten minutes without a command from me.
4. Then instinct (wishes that compete).

Workshop and play are separate sessions. On 17 December the mistake was not building, it was patching in the middle of play.
Measure every session: commands from me per 10 minutes (17 Dec: about 24), share of idle hands, success of each skill.

## 18 December, built in the night: the body, the watchdog, the skills (`terraria/limbs/README.md`)

Steps 1 to 3 of the list above exist. All of it was tested in a practice world and on old films, nothing in the live game.
Step 1: all keys up 0.47 s after a hang, at once after a kill (on paper, no real keys). Step 3: practice finds about one heart in half an hour.

What practice taught (each was a real fault of mine, found without losing a life):
- The top of a jump looks like standing still. Some "failed" jumps were only judged too early.
- Late eyes: I steered for where I had been. Now the body works out where I am from the keys it has sent.
- The order looked for hearts only at single moments and walked past some it had seen.
- Ropes are invisible to the ground reader, so the map must remember them. 160 pieces are gone quickly: rope has a price now.
- Going back again and again for a spot I fell away from wastes time. After a failed step I choose anew.

### Corrections from the literature (`literature_review_2026-12-17.md`)

| It says | Done |
| --- | --- |
| An order needs goal, limits, done-if, call-me-if, a number | `play.py`, `Watch` |
| Watch the skill from outside; same failure again and again = stop | `Watch`: no new land for 45 s, or 5 equal failures at one place |
| Map and planner before more skills | `atlas.py` |
| Measure the true delay first | `play.py delay`, for the live test |
| Practise with the reader's real kind of mistakes: in patches | `world.py`; the patches are made up, not replayed |
| Practice rejects, it never approves; count live | `play.py book` |

### First live test, in this order

1. Bag into the chest, torches on slot 3, `reward.py`.
2. `live_look.py` (no keys), then `play.py delay` on flat ground at home. Is a push really 0.8 tiles? If not, the practice world is wrong: stop and correct it first.
3. `play.py drill tries=30` near home. Compare `play.py book` with practice. What is far below goes back to the workshop.
4. `play.py hearts minutes=10` in the nearest natural cave, three times, whatever happens. Then judge.
5. Idea to check on the wiki first: a Spelunker Potion shows treasure through earth. Seeing farther is worth more than moving faster.

## 18 December: a quick decider between body and brain (the player's idea), timed

When the body calls ("nothing new in reach"), a waiting agent on low effort answers; what cannot be undone or shapes the next hour goes up (E) to Opus on high.
`limbs/decider.py` is the link (files, one command per decision), `decider_test.json` the 12 questions: 9 everyday, 3 strategic. Text only, hand-written.

| From call to order | median | slowest | model alone (median) | passed up of the 3 strategic |
| --- | --- | --- | --- | --- |
| Opus low | 2.6 s | 2.9 s | 2.0 s | 2 (the third it answered as the strategist did) |
| Sonnet low | 2.9 s | 4.2 s | 1.8 s | 3 |
| Haiku low | 2.8 s | 3.6 s | 1.8 s | 3 |

Strategist on top: 2.5 to 6.9 s. The body's own decision: 0.06 ms median, 6.3 ms for 99 of 100 (`reaction.py`, without eyes and keys).

- The three are equally fast for us. All read about 51,000 tokens (mostly cached) and write about 200 to 260. Differences of 0.2 s mean nothing here: 12 calls
  each, and Opus ran alone while Sonnet and Haiku partly ran at the same time. 0.6 to 1.1 s of each call is the link, not the model.
- Choices: 10 of 12 the same for all three. Only Opus saw that 12 pieces of rope are too few for a shaft without visible bottom.
- The strategist answered the ore question once with armour, once with a pickaxe: one answer is not a truth.
- Not shown: who decides *better*. That needs situations from practice runs where every option is played out. Not connected to the body yet.
