# Limbs: one body, its skills, and a world to practise in

Built in the night of 17 to 18 December 2026, without the game. **Nothing here has moved the real character yet.**

    brain (me)  --one order-->  play.py  -->  body.py  -->  skills.py          skills only wish (Intent), they never press a key
                                                 |
                               world.py (practice)  or  game.py (the real game) -->  keeper.py lets go of all keys when the body is silent for 0.5 s

| File | What |
| --- | --- |
| `play.py` | one order with limits: `hearts`, `goto X Y`, `drill`, `delay`, `stop`, `book`. Ends with done, or with "call: why" for the brain |
| `body.py` | decides every 0.04 s: fall > breath > life > fight > skill. Guesses where I am now from late pictures and the keys already sent |
| `atlas.py` | the map I build while looking, and the planner: which chain of moves leads where, what each costs and how often it fails |
| `skills.py` | walk, drop, jump, leap, grab, climb, off, ropedown, ropeup, hookup, rise (platforms up a wall), bridge, carve (dig only the corner), dig, torch, smash; `go` (chains them), `hearts` (the big order) |
| `game.py` | screen -> State, Intent -> keys. The only file that reads the screen and presses keys. Plays old films too |
| `keeper.py` | the watchdog, a program of its own. `keeper.py test` proves it on paper |
| `world.py` | the practice world: the game's movement, late and wrong eyes, late keys, light, ropes, hook, creatures |
| `rough.py` | a floor full of small obstacles: am I clumsy? The test that matters most to the player |
| `gear.py` | what my legs can do now: boots, second jump, horseshoe |
| `moves.py`, `exam.py`, `why.py`, `trace.py` | each limb alone; whole caves; which kind of step fails; one cave seen from outside |
| `films_test.py`, `play_test.py`, `live_look.py` | eyes on old films; the whole chain on films and in practice; the real camera without keys |
| `percept.py` | (19 Dec) what every brain reads (`Obs`) and may do (`Act`): the one language of the reasoning bench, the fight bench and the game |
| `game_obs.py` | (19 Dec) the live game in that language: `State` -> `Obs`, `Act` -> `Intent`. Brains: `troubleshoot.Loop`, `fighter.Fighter` |
| `mind.py` | (19 Dec, off by default: `MIND=1`) the troubleshooting loop inside the body, between the fight reflex and the skill. Asks me through `ask/q_*.json` (decider.py) when trouble outlasts 8 s or costs 25 % life; the body keeps going while I think. Practice (6 caves): no gain yet, 2 caves lost more life |
| `brain_body.py` | (19 Dec) those brains driving the body in the practice world: where the simulators disagree |
| `check.py` | (19 Dec) every bench and import with fixed seeds, before each commit: `check.py` (1-2 min) or `check.py full` |
| `../gamepad.py` | (19 Dec) the only window, key and mouse code for new work (no more `import autoplay`) |

## Results, all in practice (200 tries each; about the first 60 were also used while building, so a little flattering)

walk 100 %, jump 98, drop 100, leap 93, hookup 94, ropedown 94, dig 91, smash 100. **ropeup 81 %: not good enough**, so the planner prefers the hook.

| "Look for hearts", 10 minutes, 96 new caves each | a heart in | hearts per 10 min | died | fled home |
| --- | --- | --- | --- | --- |
| real cave shapes, about as few hearts as the game has | 8 % | **0.35** | 2 % | 25 % |
| real cave shapes, 4 hearts in reach | 52 % | 4.7 | 2 % | 20 % |
| made-up caves, 4 hearts | 29 % | 0.7 | 3 % | 27 % |

Read the first line: one heart in about half an hour, if practice were the truth. It is not; practice is kinder than the game.
In 65 % of those runs the cave simply ended (closed by earth). Then the body calls, and the brain must pick another cave.

On six pieces of film (9 minutes): what the eyes read agrees with the map they build at 98 to 99.9 % (median), but in the worst tenth only 88 to 99.8 %.
When I stood still, the map knew the floor under my feet in 50 to 100 % of the cases per film (few cases each). That is a weak point to watch live.
Delay measured by `delay` in practice: within 10 ms of the truth in 3 of 3.

## Rules

- Practice may throw a skill out, never approve it. Only `play.py book` (live tries) says what I can do, with its uncertainty.
- The real cave shapes (`real_land.py`) come from my own world. Only numbers come out of that exam; never draw those caves or print places.
- Bar: 1 whip, 2 pickaxe, **3 torches**, 4 bow, 5 rope, 7 mirror. (On 17 December the torches were still on 8.)
- No patching while playing. Write down what failed, repair it in the workshop.
