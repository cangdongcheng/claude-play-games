# `block` and `chop`: two units with their own checks, scored on film (21 Dec 2026)

Offline only: films `claude_59.mkv` and `claude_57.mkv`, nothing pressed. Code: `terraria/core/units.py` (`Block`, `Chop`,
helpers `pointer`, `tiles_from`, `smart_box`). The scorer drove each unit's own `before` / `act` / `seen` on `bodies.FilmBody`
(the key costs .1 s, `use`/`dig` let the film run on; `before` taken .15 s before the logged mouse-down). Times are film seconds
from the key logs (`NAME.jsonl`, "use" held), matched to `runs/20261221.trace.jsonl`.

**Read this first: the cut-offs were chosen by looking at these same calls. The scores below are a fit, not a validation.**
Only new calls (film, then live) can say whether the checks hold.

## `block item=WORD dx dy`
One click of .2 s at the point (as `use`). The check:
1. waits until .5 s after the click (the swing is over), looks, waits .5 s more, looks again;
2. reads the patch within half a tile of the point, minus the corner down-right of it where the pointer is drawn, minus the
   pointer's own pixels (white rim, dull pink fill; sampled from the film);
3. the reference colour is the item's own picture that the game draws beside the pointer (unlit);
4. done when at least 30 % of the patch changed (brightest channel by 40+) AND the share of pixels of the item's colour rose by
   at least 10 points at both looks;
5. too dark (mean brightness < 40) or the item's picture not seen: nothing is judged, no outcome, said so.
   It says when the tile already looked like the item before (block there already, or a trunk of that colour).

Truth from the frames (I looked at each call): night batch: only the first (wall foot, dy=1) was placed; the other 7 failed
(palm trunk and a zombie in the way). Day batch: the 4 wall blocks placed, the 4 roof blocks not (palm trunk at dx=-0.5; the
other 3 had nothing to rest on). After the palm was cut: 4 of 4 roof blocks placed.

| # | film s | (dx, dy) | truth | old `use` | new `block` | what `block` said (short) |
|---|---|---|---|---|---|---|
| 0 | 645.83 | (-1.5, 1) | placed | done | **miss** | too dark (brightness 16); changed 39 % |
| 1 | 653.58 | (-1.5, 0) | no | done | miss | too dark (11) |
| 2 | 661.15 | (-1.5, -1) | no | done | miss | item's picture beside the pointer not seen (a zombie's name over it) |
| 3 | 668.95 | (-1.5, -2) | no | done | miss | too dark (10) |
| 4 | 676.45 | (-0.5, -2) | no | done | miss | too dark (30); changed 31 % (zombie) |
| 5 | 684.07 | (0.5, -2) | no | done | miss | too dark (14) |
| 6 | 691.75 | (1.5, -2) | no | done | miss | too dark (15) |
| 7 | 699.38 | (2.5, -2) | no | done | miss | too dark (24) |
| 8 | 803.27 | (-1.5, 1) | placed | done | done | changed 74 %, item colour 4 -> 31 -> 42 % |
| 9 | 811.03 | (-1.5, 0) | placed | done | done | 72 %, 7 -> 43 -> 42 % |
| 10 | 817.39 | (-1.5, -1) | placed | done | done | 72 %, 10 -> 50 -> 49 % |
| 11 | 823.79 | (-1.5, -2) | placed | done | done | 69 %, 7 -> 40 -> 31 % |
| 12 | 830.29 | (-0.5, -2) | no (trunk) | done | miss | "looked like the item already before ... (a trunk?)": 39 -> 39 -> 48 % |
| 13 | 836.54 | (0.5, -2) | no | done | miss | nothing came: changed 21 %, item colour 0 % |
| 14 | 842.87 | (1.5, -2) | no | done | miss | nothing came: 13 %, 0 % |
| 15 | 849.19 | (2.5, -2) | no | done | miss | nothing came: 13 %, 0 % |
| 16 | 897.21 | (-0.5, -2) | placed | done | done | 65 %, 0 -> 29 -> 31 % |
| 17 | 903.79 | (0.5, -2) | placed | done | done | 69 %, 0 -> 38 -> 44 % |
| 18 | 910.35 | (1.5, -2) | placed | done | done | 62 %, 0 -> 30 -> 20 % |
| 19 | 916.65 | (2.5, -2) | placed | done | done | 71 %, 0 -> 29 -> 24 % |

**Score.** Old `use`: 9 of 20 right (9 of 9 placed, 0 of 11 failed). New `block`: 19 of 20 right: 8 of 9 placed (the night one
is "too dark", not a wrong "no block"), 11 of 11 failed. But 7 of the 11 failed ones were night calls that were **not judged**
(too dark / picture not seen): by day the check really decided 12 calls (8 placed, 4 failed), all right.
Margins by day: changed 62-74 % (placed) vs 13-21 % (failed); item colour rise +20..+43 points vs at most +9 (#12, the trunk).

What fooled `use`: the item's swing, the pointer, and the item's picture beside the pointer (a dirt-coloured square) all land
on or next to the aimed point; its check fired on every click (changes 23-68).

## `chop way=left|right|up | dx dy, seconds=4, item=axe`
- `dx, dy`: the pointer held on that point (as `use`); `way`: the smart cursor takes the tree (`body.dig`); the place is where
  its yellow box stands after a first .4 s of the hold, then the rest of the hold. The box is searched 15 x 9 tiles round me,
  never the bar, at yellowness 120 (at 40 or 80 sand won).
- Check: .5 s after the hold, the column one tile wide from .7 to 6 tiles above the place (not my body, not the pointer):
  trunk gone when 40 %+ of it changed. Too dark: not judged. Always says the seconds held.

| film | start s | call | truth (frames) | old check | new `chop` | what `chop` said |
|---|---|---|---|---|---|---|
| 59 | 886.76 | use dx=-0.4 dy=0.9, 4 s | palm cut | done (`use`) | done | 79 % changed, held 4.0 s |
| 57 | 109.05 | up, 3 s | palm cut | done (`dig1`) | done | box (+1.1, -2.9), 97 % |
| 57 | 143.13 | up, 3 s | cactus cut (then the palm hit, not cut) | done | done | box (-1.9, -1.8), **44 %** (short plant: close to 40 %) |
| 57 | 278.90 | left, 3 s | far palm (12 W) cut | no outcome | done | box (-10.5, +1.2), 100 % |
| 57 | 319.94 | left, 4 s | palm cut | no outcome | done | box (-6.4, -0.8), 99 % |
| 57 | 332.26 | left, 4 s | cactus cut in the first .4 s, then a palm at the box cut | done | done | box (+4.5, -2.9) (the palm), 96 % |
| 57 | 483.93 | right, 2 s | nothing cut | no outcome | miss | no smart cursor box seen: place not known |

Trunks that stood (negatives; the check alone, no axe for the first three):

| film | start s | case | truth | new `chop` |
|---|---|---|---|---|
| 59 | 830.29 | dx=-0.4 dy=0.9 on the palm by day (a Dirt click) | still there | miss: 13 % changed |
| 59 | 699.38 | same palm at night | still there | miss: too dark (29) |
| 59 | 676.45 | trunk over my head at night | still there | miss: too dark (20) |
| 57 | 144.23 | hold 2 with the box read 1.5 s in (the palm it went on to) | still there | miss: 0 % |
| 57 | 281.20 | hold 3 with the box read 2.7 s in | (I labelled it "cactus"; the box was still on the far palm, cut at ~281.8) gone | done: 100 % |
| 57 | 39.10 | dig1 left, pick in hand, nothing pressed | nothing cut | miss: no box seen |
| 57 | 70.50 | dig1 left, nothing pressed, box on a far palm | still there | miss: 0 % |

**Score.** Real holds: 7 of 7 right (6 cut = done, 1 nothing cut = miss, but for "no box seen", not "trunk still there").
Standing trunks: 7 of 7 right, 2 of them not judged (too dark). The old checks (`dig1`, `use`) were right on 4 of 7.

## What is still weak
- **Night / dark: neither check judges.** `block` missed the one real night placement on purpose ("too dark"). In the dark the
  answer is light first, then look; a check by change alone separated night calls here (39 % vs at most 31 %) but a passing zombie
  gave 31 %: too close to trust.
- **The tile grid is not read.** The block patch spans parts of neighbouring tiles; a placed block can hide under the pointer when
  the point sits on its top-left corner (rare, not seen here).
- **Colour reference = the item's picture beside the pointer.** A name shown there (hovering a creature) hides it -> not judged.
  Anything of the item's colour arriving counts (a trunk of dirt colour came close: #12 rose 9 points vs the cut-off 10).
- **The pointer mask** takes white and dull pink: a white or pink block is masked with it. The pointer colour is a game setting.
- **Chop: any big change of the column counts** (a creature, a picked-up item's name floating up over my head, leaves). A short
  plant (cactus, 44 %) sits near the cut-off; a leaning tree is judged on what is left of its column; "trunk still there" also
  covers "none was there". Way mode: the box is read .4 s into the hold, so a nearly cut plant can already be gone and the box on
  the next one (hold 5); a dim box in shade is not found at level 120.
- **Live is untested.** Splitting the way-mode hold into .4 s + rest calls `dig_toward` twice (its smart-cursor check runs twice;
  its 2.5 s no-outcome stop still applies). Not seen live.
- Only 20 block calls (one item: Dirt, one place) and 7 axe holds (palms, cacti; day) were scored, on the cut-offs set from them.

## Self-tests
`units.py selftest`, `live.py selftest`, `spine.py`: ALL OK. The stand-in world now has an axe on slot 6, a trunk on request
(`tree=True`), and paints the block in dirt colour with the item's picture beside the pointer; existing units' tests unchanged.
New honest cases: block at night (too dark), block where one stands already, chop at no trunk, chop by way with no box.
