# The life reader, made robust on the human's films (21 Dec)

`terraria/heart_reader.py` (new), called by `little_hands.hearts/life` (same interface); `core/readers.py` gates "slain".
Test: `core/life_reader_test.py` (labels, shadow counts, sheet); truth `core/life_truth.json`. Nothing was tried in the live game.

## What was wrong (picture: `docs/player_run_2026-12-21/life_reader.png`, eye / old / new written on each crop)

The old reader cut "heart pixels" (bright red OR dark red) into boxes by runs of rows and columns, and read each box's red against the reddest box.
1. Crimson tiles (pink lines, player_11 212.5, 452.9, 1414.6 ...) are "bright red": they become boxes of their own or join hearts, so max read 60-500 and life anything.
2. Dark cave walls (player_10 674.5) pass the "dark red" test (R 35-95, G < 20): the wall joins the hearts into a few big boxes (100/100 read 28/80).
3. Two rows (12-14 hearts): life against the reddest box; the reddest (the pulsing last heart, compression) is ~12 % redder than the rest, so full hearts read ~0.9 of max (240 -> 213); with a background behind row 2 the count of boxes went wrong too (max 500-700).
4. The full map (and its dark pixels) gave a few boxes with no red: life 0 of 20-260, every heart "dark" = dead (7 false deaths).
5. "You were slain" text test: pink pixels in a centre box; pink trees by day, lava in the rain, the Eye fight's damage numbers pass it (10 false deaths).
The film squeeze was not a cause: row 1 sits on the same pixel rows in my films and the player's.

## The new reader

A heart slot = gold frame (ring) + a heart-shaped inside that is all heart red (bright = filled, dark = empty); slot patch measured on 69 slots.
Grid: pitch 16 film px, scaled by the picture width found from the crop width; row 1 offset (+-4 px) and row 2 distance (16-25 px) searched on the picture.
A partial heart is drawn smaller in the middle: fill = sqrt((bright share - .045) / (.88 - .045)), continuous (the last heart pulses; a step would be a "hit").
Unknown, not a number: fewer than 5 slots, a slot after a missing one, or fills not "full..., one partial, empty...".
Slain: the text now counts only when every heart shown is dark; the map gives "unknown", never dead.

## Before / after

Labelled set (`life_reader_test.py labels`): 220 moments, 210 with hearts shown, 10 hidden (map); labels written by eye before the new reader existed.

| | old | new |
|---|---|---|
| within 5 % of the eye, film 1280 x 720 | 94 of 210 (45 %) | 210 of 210 |
| same, scaled up to the live 1920 x 1080 | 123 of 210 (59 %) | 210 of 210 |
| max right (film / 1920) | 110 / 26 of 210 | 210 / 210 |
| wrong numbers (of 220) | 121 (55 %) | 0 |
| unknown while shown / hidden said unknown | 0 / 5 of 10 | 0 / 10 of 10 |
| time per call, median (film / 1920) | 0.31 / 0.66 ms | 0.80 / 1.16 ms (first call of a crop size ~100 ms: its index) |
| readers_test.py "life" (my 20 Dec truth) | 47 of 49 | 49 of 49 ("slain" 76 of 77 both) |

Shadow (`shadow.py run`, whole films, 10 ticks a second; "back" = life at or over the old value within 1 s, my count):

| | old | new |
|---|---|---|
| player_10/11/12 "hit" events | 1847 (339 / 1152 / 356) | 284 (70 / 125 / 89) |
| of them back within 1 s | 1101 (231 / 697 / 173) | 9 (2 / 3 / 4) |
| false "dead" | 17 (+2 repeats in the lava death) | 0 |
| deaths caught within 0.5 s | 8 of 8 (+0.17-0.27 s) | 8 of 8 (+0.17-0.27 s, the same ticks) |
| my films claude_18/22/23/27/33/38 "hit" events, back within 1 s | 28, 3 | 26, 1 |
| deaths of claude_18 (38.6 s) and claude_23 (26.67 s) | caught | caught, same ticks |

loop.py, loop_test.py stand and replay, live.py, readers.py, shadow.py, heart_reader.py selftests: ALL OK, no expectation changed.

## Still not robust

- Only the "Fancy" hearts at 100 % interface scale on a 1920-wide game; Classic or Bars hearts, other scales or widths: unknown (or wrong if the grid happens to fit).
- Golden hearts (life over 400, Life Fruit) are not heart red: unknown.
- Under about 4 points (a heart smaller than ~0.22) reads 0: 3 looks of that at very low life would be "dead".
- Something over heart 1-5 only (cursor, dragged item, tooltip) gives unknown for that tick; over row 2 slot 1 it would cut max to 200.
- Death under the open map is felt only when the map closes. The text test alone is still weak; it is safe only because of the hearts gate.
- Labelled set: 220 moments of three films of one human, by my eye; the live game (1920 x 1080 grab) was tested only as the film scaled up 1.5 x.
