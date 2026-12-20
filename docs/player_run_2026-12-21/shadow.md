# My fast loop as a shadow beside the human's play (player_10, 11, 12), 21 Dec

`terraria/core/shadow.py`: the real `loop.Loop` and `bodies.LoopBody` on the film, no task, no stance, every order "carry on", `low_at` 40.
Full rate everywhere (10 ticks a second of film, no sampling): 29 783 / 35 376 / 17 573 ticks in 1415 / 1646 / 570 s wall, two at a time.
Recorder pauses skipped as jumps (memory of life, hits and pictures forgotten): player_10 nine (as listed, three under 1.1 s),
player_11 one not in the list (3397.7-3460.2 s), player_12 none. Rows: `terraria/core/runs/shadow_player_1X.jsonl` (not committed).
"By eye" = hearts counted on enlarged crops of the film picture; ~ = to about half a heart.

## 1. Senses against the pictures

Life, 30 moments (10 a film, spread). Reader = the loop's life at that tick; eye = hearts x 20 of max shown.

| film | s | eye (max) | reader | | film | s | eye (max) | reader | | film | s | eye (max) | reader |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | 100 | 100 (100) | 96 | | 11 | 200 | 140 (140) | 138 | | 12 | 100 | 260 (260) | none: bag open |
| 10 | 500 | 100 (100) | 100 | | 11 | 600 | 160 (160) | 158 | | 12 | 300 | ~252 (260) | 220 |
| 10 | 800 | 100 (100) | 99 | | 11 | 1000 | 160 (160) | 157 | | 12 | 500 | 260 (260) | none: bag open |
| 10 | 1200 | ~92 (120) | 87 | | 11 | 1400 | 160 (160) | 153 | | 12 | 700 | ~234 (260) | 200 |
| 10 | 1500 | ~105 (120) | 100 | | 11 | 1800 | 200 (200) | 196 | | 12 | 900 | ~100 (280) | 94 |
| 10 | 1700 | ~85 (120) | none: bag open | | 11 | 2200 | ~203 (220) | 197 | | 12 | 1100 | 140 (280) | 137 |
| 10 | 2200 | ~102 (120) | 99 | | 11 | 2600 | 240 (240) | 213 | | 12 | 1300 | 280 (280) | 251 |
| 10 | 2600 | 120 (120) | 119 | | 11 | 3000 | 240 (240) | 204 | | 12 | 1500 | 280 (280) | 251 |
| 10 | 3000 | 140 (140) | none: bag open | | 11 | 3300 | 240 (240) | 215 | | 12 | 1650 | 280 (280) | none: bag open |
| 10 | 3400 | 140 (140) | 136 | | 11 | 3500 | ~184 (240) | 178 | | 12 | 1750 | 280 (280) | none: bag open |

Within 10 %: 17 of 30. Low by 10-16 %: 7, every one with 12-14 hearts (two rows). Unknown: 6 (inventory open: `menu` true).

| sense | result |
|---|---|
| dead, 8 deaths | fired 8 of 8, 0.17-0.27 s after the last heart went dark (frame by frame, table 2) |
| false dead | 19: full map opening 7 (10: 2103; 11: 516.6, 905.3, 1471.4, 1519.9, 2445.5, 2621.5); "You were slain" text reader on a living picture 10 (10: 2114.9, 2170.5, 2185.5, 2206.2 crimson desert by day; 11: 1840.8 rain at night; 12: 1717.8, 1729.2, 1729.6, 1734.1, 1739.3 Eye of Cthulhu fight); repeats inside the real lava death 2 (11: 704.0, 704.6, after "found" at 701.7 on the death screen) |
| night | 15 of 15 surface moments right (day 7, night or dusk 8); all 15 underground moments read "night" (the reader is "upper picture dark") |
| life unknown | 787 / 963 / 468 s (bag or map open); "senses lost" 82 / 118 / 58 episodes, 750 / 887 / 435 s; each would have frozen without the carry-on order |
| life misreads | 245 / 773 / 185 of 339 / 1152 / 356 "hit" events bounce back within 1 s with no heal key (misreads). Seen causes: crimson-lit tiles (pink lines) behind the hearts (11: 212.5, 452.9, 1414.6, 1768.9, 1786.5); dark cave wall behind them (10: 674.5, full hearts read 28); second row of hearts read short by ~25-30 (11: 2600-3300; 12: 300, 700, 1300, 1500) |

## 2. The 8 deaths (life: reader / eye; keys over the 30 s before the hearts emptied)

| film, emptied (cause) | dead fired | life -30 / -10 / -3 s | hit events in 30 s | "hits" (s before: life) | "low" (s before: life) | human's keys, 30 s |
|---|---|---|---|---|---|---|
| 10, 634.27 (slime) | +0.23 | 40/~48, 9/~12, 12/~16 of 100 | 6 | 28.3: 59; 23.6: 7 | 28.3: 39; 26.8: 29 | left .14 right .27, use .68, 8 jumps, heal 1 |
| 10, 705.40 (explosives) | +0.20 | 42/100, 99/100, 99/100 | 17 (674.5 checked: misread) | 28.8..21.6: 5 events (misreads) | 30.0, 23.6, 22.5 (misreads) | left .60 right .04, use .26, 6 jumps, heal 0 |
| 10, 923.90 (piranha, water) | +0.27 | 46/~52, 32/~40, 37/~40 of 120 | 2 | none (3 hits spread over 37 s; pause at 909 reset the window) | 23.6: 28; 14.3: 28 (re-fired after the pause) | left .07 right .57, use .33, 15 jumps, heal 0 |
| 10, 3157.53 (Wall Creeper) | +0.24 | 123/~134, 129/~136, 59/~60 of 140 | 5 (5.0-0.7 s) | 3.2: 79 | 1.6: 32 | left .31 right .05, use .57, 9 jumps, heal 2 |
| 11, 700.83 (lava) | +0.17 | none (bag)/160, 151/~155, none (bag)/~158 of 160 | 8 | 6.5: 150; 4.6: 156 | 4.2: 40 | left .27 right .03, use .23, 4 jumps, heal 0; bag open at death |
| 11, 1168.60 (explosives) | +0.20 | 156/160, 136/~152, 128/~150 of 160 | 6 | 18.8: 142; 6.9: 136 | none | left .48 right .08, use .33, 3 jumps, heal 0, hook 1, mount 1 |
| 11, 3594.40 (explosives) | +0.23 | 160/~170, 184/~190, 159/? of 240 | 9 | 21.0: 150; 4.4: 194; 2.1: 143 | none | left .40 right .03, use .40, 10 jumps, heal 0 |
| 12, 1032.40 (goblins) | +0.20 | 86/~92, 33/~32, 32/~30 of 280 | 10 | 23.3: 94; 19.3: 57; 7.3: 40 | 12.9: 27 | left .33 right .44, use 1.00, 12 jumps, heal 1 |

## 3. Over all three films

| | player_10 | player_11 | player_12 |
|---|---|---|---|
| minutes with life read: bright upper picture / dark | 6.8 / 29.7 | 5.9 / 36.9 | 10.1 / 11.4 |
| "hit" events: bright / dark (per minute) | 44 (6.5) / 295 (9.9) | 215 (36) / 937 (25) | 155 (15) / 201 (18) |
| same, without the 1-s bounces | 17 (2.5) / 77 (2.6) | 87 (15) / 292 (7.9) | 96 (9.5) / 75 (6.6) |
| "hits" events (would have frozen) | 94 | 359 | 107 |
| "low" events | 77 | 81 | 19 |

"hits": 560 events; 18 of them came within 30 s before one of the 8 deaths. 20 drawn at random, checked by eye (hearts at -15, +0.5, +10, +30 s):
15 had no life lost; 5 had (10: 554.3; 11: 212.5, 871.7; 12: 693.8, 992.9). Of those 5 in the next 30 s: 3 fine (lost under one heart more),
871.7 down to ~1 heart and lived, 992.9 down to ~1.8 hearts and died 39.5 s after (the goblin death).
"low": 177 events; 12 at random by eye: 11 at 4 or more hearts (misreads), 1 at ~2.3 hearts (10: 1748.9).
At or under 40 by eye (reader runs of 1 s or more, each checked): 10: 608-634 (died), 900-924 (died), 3156-3157 (died), 3581 (4 s, heal pressed,
~6.5 hearts 10 s later); 11: 879-903 (heal pressed once, lived, ~6 hearts by 925); 12: 1020-1032 (died). About 90 s in all; 2 of 6 lived.

## 4. Footing on the human's dig, player_10 147.2-155.0 s

Film picture scaled 1.5 x to 1920 x 1080 (the film is 1920 x 1200 squeezed, so the scaled picture is 10 % short in height).
79 pictures: "2 tiles" 58, "3 tiles" 0, nothing (no box found) 21. Edges -6 to -4 px from my centre, margin 0-2 px; the box alternates
between the two columns under the body. Pictures: a shaft two tiles wide, the dirt count on the pickup text 6 at 150.5 s and 14 at 155.5 s.
Scaled to 1920 x 1200 instead: 4 of 79 read (the box is then 24 px high, outside the reader's 2 px tolerance). Keys: `use` held, no Shift.

Inference (mine): most "hit", "hits" and "low" events on these films are life-reader misreads, so the counts above say more about the
reader on this character and these backgrounds than about the "hits" rule; the deaths from full or high life (explosives 3, lava 1)
came with no "low" and, for 705.4, no event in the last 17.9 s.
