# Integrating the player's second run (21 Dec 2026): what goes to which level

The rule for placing a lesson is the spine's own: **a lesson lives at the lowest level whose own prediction it changes.** A number goes where the number is predicted; a rule about choosing goes where goals are chosen. Nothing learned at one level is written as a special case into another.
Each level is verified and validated by itself before the level above may use it (tune rows before 20 Dec 20:20, held-out after; the player's films are a third, independent source).

| Level | What it predicts | What comes in from the player's run | What changes | How it is checked |
|---|---|---|---|---|
| L0 body alone | where I am after a walk, a jump, a fall, and when | true-speed movement (their game ran at about 0.95; mine at 0.68 when the old numbers were fitted) | numbers only: `world_calib.json` | my held-out walks replayed, compared in game seconds (now 0.75 of simulated time) |
| L1 a tool on land | tiles dug, blocks placed, per second | their straight dig: 0.9 tiles/s, still pointer, two tiles underfoot (already built into `Descend`, not yet seen live) | numbers; nothing new to build | my held-out digs; a live rate once play resumes |
| L2 one enemy | hits given and taken in one fight | their slime fights with the same sword and life as mine; the two unmeasured sword-throw numbers | numbers: `foes_calib.json` | my held-out fights stay or do not stay in the predicted band |
| L2+ several enemies (new) | how fast a group is cleared, at what cost | the goblin army: cleared share against time, life lost, means in hand | a measured reference case first; a model only after | not built: reference only |
| every level (the loop) | progress by a deadline | "just by looking at my kill rate" | **a rate check**: any repeating task states its progress measure; the loop reads the rate over a short window and raises "slow" as its own event. Detection is one mechanism for digging, walking, fighting, farming | stand-in tests; replay of my slow fights and digs of 20 Dec: would it have fired, and when |
| L3 a situation | which means meets a need here | changed arrows for group damage; torches make the way back cheap; went round the spiders | `means.py` gets needs beyond light (kill one, kill a group, get past, get down), each with several means and a check that it worked. "Slow" from below is answered here by the next means, not by more of the same | the player's decisions at this level: does my choice match theirs |
| L4 goals | which state to work towards next, by which way | the same target states in both runs; a way is dropped when it stops giving; the goal is kept and the route changed; trying the goal is a cheap test when failing is cheap | a table of target states, each with a sure way and a lucky way and a measure of progress; one rule for leaving a way (its rate fell to nothing or its supplies ran out); the cost of failing as an input | the player's decisions at this level from both runs; agreement counted, disagreements looked at one by one |
| the spine (reflecting) | why an outcome did not come | "maybe the torches near my home decreased the eyes spawn rate, so i moved" | after a miss: ONE stated cause and ONE change, then the same measure again. A record with those three fields | whether the change was followed by the measure, in my own run logs |

## What is not integrated, on purpose
- Their deaths to trap chests: luck, by their own word. No rule.
- Boredom as the trigger for the arena: I have no such signal; the part I can use is "try when failing is cheap".
- Anything about bosses: my character is far from one.

## Order and who does it
Bottom-up, because each level consumes the numbers of the one below.
1. Tonight, in parallel, by three agents: L0/L1 numbers from the true-speed film; L2 numbers and the swarm reference; a data set of the player's decisions from both runs (reasons only in their own words).
2. By me (design, contracts, review): the rate check in the loop; the needs-and-means table widened; the goal table and its rule; then the comparison of my play with theirs level by level.
3. Nothing of this is validated until it has been seen live. Live play stays off until the player says it resumes.

## Added 03:22: a new means is calibrated before it changes habits
The player on their mount (first time using it; ridden through the goblin army and the Eye fight, 4 jumps in 77 s): "having the mount and feeling comfortable with it after doing my own calibration and adjustments, I guess it also changes the mobility habit."
For my levels: a new means of moving changes L0's numbers (speed, jump, fall) before anything else. The order is fixed: measure the body with the new means in a safe place (L0), only then let the situation level (L3) use it and change how I move. A means that is in the bag but not calibrated does not count as owned by the chooser. To measure on their film: when the mount was first used, and how long before it was first used in a fight.

## Done 03:23-03:30: the rate check (the loop, every level)
- `loop.py` `_slow`: a task may give `progress` (a number that grows) and `rate` (expected a second, over a span). Under half of the expected rate over the last span the loop says **"slow"** once for that task, with the numbers, owned by the task. The standing order "slow" decides what happens (another task, or freeze so that I look); with no order the task goes on to its own deadline and I have been told. (No order = no freeze for now, so that replays of old runs do not change; to be made a freeze by default once the replays state the old rule themselves.)
- `holds.py`: walking (4 tiles/s expected, 3 s), digging down (0.9 tiles/s from the player's hand, 6 s), tunnelling (0.4 tiles/s, 8 s). Not while backing off or standing to fight after a hit. Fighting and farming have no progress reading yet: my senses do not count kills.
- Verification: loop self-test case 17 (3 where 10 are expected: said once after one span, not after the budget; with the order: frozen; 3 where 5 are expected: silent). All other self-tests ALL OK.
- In the simulated world: silent on a clear walk of 30 tiles, on steps of 2 every 6 tiles, and on a 6-tile dig; against an 8-tile wall it speaks at 4.1 s where the task's own deadline came at 10.6 s: 6.5 s earlier. Not validated live.
