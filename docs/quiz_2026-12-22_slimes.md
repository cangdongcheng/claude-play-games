# Quiz 22 Dec 2026, 08:44: "kill 20 slimes. Make sure 20 and not 21 or 19."

Claude 4 in Claude Test 1, by day, standing with the sword guard about 30 tiles east of spawn. Film claude_64.
A kill is counted only when I saw it in the kill camera's frames (`core/kill_cam.py`, about 3 frames a second, all the time the
sword swings): the slime's death burst, then its Gel picked up. The sword swings in no other time.

| n | window, second | evidence |
|---|---|---|
| 1 | w02, 24.8 s | grey slime (named "Slime" under the pointer at 16.5 s) bursts at my sword, damage 12; then "Gel (2), 26 Copper" |
| 2 | w02, 35.2 s | slime with a red cap bursts at my feet, damage 8; then "Gel (2), 33 Copper" |
| 3 | w02, 55.9 s | second grey slime, bar red, bursts, damage 7; then "52 Copper, Gel" |

Not mine and not a slime: w02 5.2 s, the first slime landed on a Bunny and killed it.
| 4 | w03, 34.9 s | Green Slime (named under the pointer at 32.4 s), bar yellow, gone at my sword, damage 8; then "2 Copper, Gel" |
| 5 | w03, 36.7 s | slime with a green leaf on top (named "Slime" at 18.5 s), bar red, bursts at my feet, damage 5; Gel goes 1 -> 3, "38 Copper" |

## Result: FAILED. 5 of 20 when the player called time (09:00): "I think 10 minutes up and you have failed."
The quiz was given about 08:42. I had read it as untimed; the limit was 10 minutes, as in the quiz before. I did not ask.

Where the 18 minutes went:
- 08:42-08:47  the fall. I was frozen in mid-fall in my own shaft (about 24 tiles fallen, 9 left before it killed). I closed the
  frozen game and rejoined: back at spawn, life 100. Five minutes, most of them reading and measuring.
- 08:47-08:50  building the kill camera, a first window with no slime.
- 08:50-08:56  two guarded windows: 3 kills + 2 kills, 6 hits on me. About 2.5 minutes of game, the rest was me reading enlarged
  frames to count (about 15 pictures for 5 kills).
- 08:56-09:00  dusk: dug in 6 tiles and roofed over (the place task cannot aim a tile live: two tries lost; the `use` unit did it).

What held: the count is exact as far as it goes (every kill has its frames); no death; the roof (2 dirt, by `use ... dy=-2`).
What failed: pace. 5 kills cost 6 minutes of clock for 2.5 of game. Standing and waiting for slimes to come is slow, counting each
kill from pictures after the window is slower, and I spent the first 5 minutes on one fall.
