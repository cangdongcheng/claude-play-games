# Eye of Cthulhu, measured before it is tried (20 Dec 2026, offline)

Files: `eye.py` (boss, arenas, bow, the verb `fight`, tables), `eye_film.py` (reads player_09), caches `eye_film.json`, `eye_table*.json`, `eye_sense*.json`.
Every number in `eye.py` is marked (wiki) / (source, from memory = guess) / (film) / (guess). Wiki: life 2800, defence 12 → 0, contact 15 → 23,
Servants 8 life / 12 damage, bows and arrows (Gold Bow 11 dmg, 6.6 vel, use 26; Flaming Arrow 7, 3.5), Minecart 48.75 tiles/s. The wiki gives
NO speeds or timings for the Eye: dash speed, hover time, servant homing, spin are source-from-memory guesses (hover time fitted to the film).

## 1. Film vs model (user's gear: Gold Bow + Flaming, 400 life, def 9, platforms; policy `user`; 100 fights)

| | film (player_09) | model as built | model, hits x0.6 (`EYE_HITS=0.6`) |
|---|---|---|---|
| fight seconds | 100.0 | 105 (100-114) | same |
| phase 2 begins / lasts, s (bar icon) | 69.8 / 30.2 | 70.5 / 34.1 | same |
| share of time firing | 0.87 | 1.0 | 1.0 |
| Eye distance / height above me, tiles | 18.9 / 8.9 | 15.4 / 7.4 | 15 / 7.1 |
| close passes < 5 tiles | 6 (Eye seen in 80 % of frames) | 10 (7-13) | 10 |
| lowest life of 400 | 261-299 (14 of 20 hearts) | **166** (94-228) | 280 (219-339) |
| hits taken, arrows landed | not readable | 22, 0.70 | 13, 0.70 |

Kill speed matches the film (proven: time, phase change). Damage taken does NOT: the model takes ~2x the user's damage.
`EYE_HITS=0.6` (40 % of contacts skipped) is a fit, not a cause; the cause is unknown (Servant homing changed nothing; candidates: dash
aim, the user's turns every 4.5 s, hitbox shape). Read the two tables below as bounds: raw = clumsy pilot, x0.6 = as good as the user.

## 2. Win rate, best policy `dodge` (run, turn at ends, jump every 1.5-4 s and when a dash comes at me), no potions / 5 Lesser Healing

As good as the user (x0.6):

| weapon | life | def 0 | def 5 | def 9 |
|---|---|---|---|---|
| Wooden + Wooden | 300 | 0.00 / 0.03 | 0.02 / 0.07 | 0.04 / 0.08 |
| Wooden + Flaming | 200 | 0.08 / 0.39 | 0.19 / 0.65 | 0.39 / 0.79 |
| Wooden + Flaming | 300 | 0.31 / 0.68 | 0.64 / 0.87 | 0.85 / 0.96 |
| Iron + Flaming | 100 | 0.06 / 0.32 | 0.14 / 0.56 | 0.23 / 0.78 |
| Iron + Flaming | 200 | 0.44 / 0.79 | 0.67 / 0.96 | **0.88** / 0.99 |
| Iron + Flaming | 300 | 0.91 / 0.97 | 0.99 / 1.00 | 1.00 / 1.00 |
| Gold + Flaming | 100 | 0.14 / 0.50 | 0.22 / 0.73 | 0.42 / 0.82 |
| Gold + Flaming | 200 | 0.73 / 0.95 | **0.89** / 0.99 | 0.98 / 0.99 |
| Gold + Flaming | 300 | 0.99 / 0.99 | 1.00 / 1.00 | 1.00 / 1.00 |

Model as built (raw):

| weapon | life | def 0 | def 5 | def 9 |
|---|---|---|---|---|
| Wooden + Flaming | 300 | 0.00 / 0.01 | 0.00 / 0.09 | 0.04 / 0.20 |
| Iron + Flaming | 300 | 0.08 / 0.22 | 0.23 / 0.53 | 0.51 / **0.81** |
| Gold + Flaming | 200 | 0.05 / 0.22 | 0.18 / 0.49 | 0.40 / 0.75 |
| Gold + Flaming | 300 | 0.47 / 0.72 | 0.75 / **0.97** | **0.97** / 1.00 |

(All other raw cells, incl. every 100- and 200-life Wooden/Iron cell, < 0.30.) Policies, mean win over all cells, x0.6: dodge 0.49, kite 0.47,
user 0.45, cart 0.09, stand ~0 (raw: dodge 0.15, user 0.13, cart 0, stand 0). Wooden + Wooden never passes 0.40: 3 damage a shot in phase 1.
Median fight: Gold 105 s, Iron 145 s, Wooden + Flaming 225 s, Wooden + Wooden ~465 s (dawn cap 480 s, a guess). n = 100: ±5 points of noise.

## 3. Sensitivity (`dodge`; win rate)

| cell | aim error 1 / 2 / 4 tiles | lag 0.15 / 0.25 / 0.4 s |
|---|---|---|
| x0.6, Iron + Flaming, 200 life, def 9, no potions | 0.88 / 0.70 / 0.43 | 0.91 / 0.88 / 0.47 |
| raw, Gold + Flaming, 300 life, def 5, 5 potions | 0.92 / 0.83 / 0.45 | 0.97 / 0.92 / 0.62 |

## 4. Seeing the Eye live (player_09, 1280x720 film of a 1920x1200 game: 10.67 px/tile across, 9.6 down)

- Boss bar (bottom middle, x 490-789, y 686-690): red fill = life share, exact except 0.42-0.60 hidden under its number. Its left icon
  switches eye → mouth at phase 2 (read 640.5 s; that is how phase 2 was timed). Most reliable signal.
- Hearts (top right, 2 rows of 10): readable to a whole heart only (20 life); a hit (10-19 life) is often invisible.
- Sprite: `eye_film.find_eye(frame)` — pale-beige sclera blob, or orange when burning; ≥350 px in a 60x60 block, UI masked. Scored by eye on
  28 frames: 24 of 27 found, 0 wrong places, 1 correct "none"; misses: blurred dash, phase-2 mouth form (2). Over the whole fight it finds the
  Eye in 80 % of frames. Against the user's pointer while firing (413 frames): direction differs by 6.9° median, 14.8° at 80 %.
- Minimap icon: present in the map frame top right, not tested tonight (retired/radar.py read the Empress that way).
- `find_eye` assumes the film's 1280x720 layout; the live 1920x1080/1200 grab needs a resize to 1280x720 (and the squeeze checked) first.

## Conclusions

1. Minimum gear at 80 % for `dodge`, as good as the user: **Iron Bow + Flaming Arrows, 200 life, defence 9** (0.88), or defence 5 + 5 potions (0.96); Gold Bow: 200 life, def 5 (0.89).
2. With the model as built (pilot takes ~2x the user's damage): **Gold Bow + Flaming, 300 life, def 5 + 5 potions (0.97) or def 9 (0.97)**; Iron needs 300/def 9/potions (0.81).
3. Plan for the second line: it is the user's own lesson ("15+ hearts, bow, good arrows, platform") and the pilot will not dodge like them.
4. Movement: keep running and jump at dashes (`dodge`, `kite`, `user` within 5 points). Standing still loses always. The minecart is worse, not better (lag x 48 tiles/s spoils my aim and the cart runs into Servants) — proven only in the model.
5. Flaming Arrows decide more than the bow: Wooden + Wooden never wins (3 damage a shot vs defence 12).
6. 5 Lesser Healing Potions add 10-40 points near the threshold; heal at 35 % of life.
7. Aim error 2 tiles costs ~10-20 points, 4 tiles ~45. Lag 0.4 s costs 30-40 points; 0.15 s gains 3-5. Keep the loop at 0.25 s or under.
8. Proven by the film: fight length, phase-2 time, kill speed of Gold + Flaming, Eye height; the bar and icon readers.
9. Guessed: all Eye speeds and timings (wiki has none), Servant behaviour, regen, dawn cap, cart jump and bumper, the 0.6 damage fit.
10. Sensing in the model is the Eye's true place + 0.15-tile noise; live the finder misses 20 % of frames, which the model does not include.
