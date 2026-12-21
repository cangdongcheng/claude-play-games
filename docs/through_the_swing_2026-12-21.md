# How walkers and Demon Eyes got through a held sword swing (21 Dec 2026)

Offline reading of films claude_53, 54, 59 and 60 plus their key logs. Nothing was sent to the game. Frames are 1280 x 720 (10.67 px a tile), about 15 a second. Strips: 20 x 10 tiles at 2x, then 12 x 7 tiles at 3x, brightened, for the 1.6 s and 1.05 s before each hit. Distances are read by eye with a tick every tile, about ±0.5 tile.

## Answer

Neither (a) nor (b) is the main cause. **In 6 of 9 hits the sword was swinging on the side away from the attacker.** The blade's arc ended low on the far side, and the enemy walked or flew in from behind me. In 4 of those 6, the start of the backswing (blade up and behind my head) clipped the enemy once, 1.3-2.4 tiles out. It did not stop it, and it touched me 0.13-0.2 s later. In the other 2 (both Demon Eyes) no blow landed before the touch.

In every one of these 6 the key log says the pointer was on the attacker's side, but the sword swung the other way. The logged pointer side is not the side the sword swings.

- Facing E with the pointer logged W: hits 1, 4, 6, 7, 8.
- Facing W with the pointer logged E: hit 9. Here `left` was held at the press.
- Hit 4: `right` was held at the press.
- Hit 7: `right` was held 2.5 s before.

My guess is that the facing came from the last walk key or an earlier swing, not from the pointer. The films cannot show which.

## Per hit

Weapon: the blade looks like the Wooden Sword in every strip. The loop's events say slot 1 is the Wooden Sword. I did not read the hotbar highlight. `use` was held without a break through the 3 s before every hit (no gaps in the key log).

| # | film, s | attacker (my read) | side the sword swung | my blows on it in the last 3 s: distance when landed → after | last blow → touch | mid-swing at touch | verdict |
|---|---|---|---|---|---|---|---|
| 1 | 53, 328.70 | zombie, W (≈3.3 W at 328.07, 1.3 W at 328.53) | **E** (pointer logged W since 313.08) | one, orange 9 at 328.47, ≈1.3 W, from the backswing start; not visibly thrown | ≈0.2 s | yes | **c**: swing faced away |
| 2 | 53, 329.42 | zombie, E (dark, hard to see) | E | one, orange 6 at 329.27, ≈0.6-1 E; nothing earlier on it | ≈0.13 s | yes | **a**, low confidence. Hit 1's knockback carried me E toward it |
| 3 | 53, 588.27 | **a creature dropping down the shaft from above.** The E zombie was held at ≈2.8-3.3 E | E | on the E zombie: orange 6 at ≈588.20, ≈3.3 E; it stayed at about 3 tiles | n/a | yes | **c**: came from above. Film repeats frames at 587.40 and 587.47 (a gap) |
| 4 | 53, 746.90 | zombie, W (≈4.5 W at 746.13, ≈2 W at 746.67) | **E** (`right` held at the press, 682.22) | one, orange 6 at ≈746.70, ≈2 W, backswing start | ≈0.17 s | yes | **c**: swing faced away |
| 5 | 54, 229.89 | zombie climbing out of a 1-tile hole just E, below the arc | E (pointer E) | orange 10 at ≈228.3 on a zombie in the hole (≈+1 E, 2 down), 1.5 s earlier. Then orange 6 at 229.80, ≈1 E, already level with my feet | ≈0.07 s | yes, at the end of the down stroke | **a**: came from below the arc, first blow on arrival |
| 6 | 59, 476.26 | Demon Eye, W, head height | **E** (pointer logged W since 471.34) | none before the touch (orange 7 comes after) | n/a | yes | **c**: swing faced away |
| 7 | 59, 1386.26 | zombie, W | **E** (`right` at 1383.33; hold restarted at 1385.86 with pointer W) | one, orange 4 at ≈1386.07, ≈1.5 W, backswing start. I had been hit at 1385.53 too | ≈0.2 s | yes | **c**: swing faced away |
| 8 | 59, 1398.14 | zombie, W (4.5 W at 1397.40, 2.2 W at 1397.93) | **E** | one, orange 4 at ≈1398.00, ≈2.3 W, backswing start. It kept coming to ≈1 W | ≈0.13 s | yes | **c**: swing faced away |
| 9 | 60, 238.85 | Demon Eye, E, head height (+5 at 238.27, +1.5 at 238.67) | **W** (`left` held; pointer logged E) | none | n/a | yes | **c**: swing faced away |

Counts:

| verdict | hits |
|---|---|
| (a) timing | 2 (hits 2 and 5; hit 2 low confidence) |
| (b) throw too short | 0 |
| (c) swing faced away from the attacker | 6 (hits 1, 4, 6, 7, 8, 9) |
| (c) came from above | 1 (hit 3) |
| cannot tell | 0 |

No hit showed a clean (b), where a blow from the front of the arc threw the enemy back and it walked in again. The single back-arc clips in hits 1, 4, 7 and 8 never threw the enemy away.

## Swing time and reach

- **One swing** (blade behind and up to blade behind and up), Wooden Sword:
  - **0.333 s** in claude_54 (228.40 / 228.73 / 229.07 / 229.40), claude_59 (475.27 / .60 / .93 and 1397.27 / .60 / .93) and claude_60 (237.93 / 238.27 / 238.60). That is n = 4 holds, 2-3 cycles each.
  - **0.40 s** in claude_53 (327.40 / 327.80 / 328.20). That is n = 1 hold, 2 cycles; the game may have been running slower there.
- **Reach** (horizontal distance from my middle to where an orange number was born):
  - Front of the arc: furthest **≈3.3 tiles** (claude_53 at 588.20), n = 1 clear case.
  - Back of the arc (the start of the swing): 1.3-2.4 tiles (n = 4: hits 1, 4, 7, 8).
  - Numbers are born above the creature, so these are its position ±0.5 tile.

## What I could not read

- claude_53 is a dark cave. In hits 1 and 2 the zombie, the Guide (speech bubble, standing close to me) and my body overlap, so hit 2's attacker and distances are uncertain.
- I did not check the lit hotbar slot.
- I did not measure how far each blow threw an enemy. In the 4 back-arc clips the enemy kept coming with no visible throw.
- I did not find out why the facing differed from the logged pointer.

## Strips

All three are in `C:\Users\CANG_DONGCHENG\project\claude-play-games\terraria\core\runs\`. The yellow tick is my middle and each white tick is one tile.

- `through_swing_a_claude54_229.jpg`: clearest (a). The zombie rises from the hole on the swing's side, below the arc, and is first struck as it touches.
- `through_swing_back_claude59_1398.jpg`: clearest swing-faced-away case. The zombie walks in from W while the blade sweeps E, and the backswing clips it once at about 2.3 tiles.
- `through_swing_above_claude53_588.jpg`: from above. The E zombie is held at about 3 tiles while something drops down the shaft onto me.
