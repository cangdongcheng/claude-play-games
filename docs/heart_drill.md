# Heart drill: "a heart is in the picture at (dx, dy) tiles from me" (written 21 Dec night, offline)

dx east +, dy DOWN + (the `use` unit's convention: tiles from my middle). Every step marked **NEVER RUN LIVE** has not happened in the game.
Commands from `terraria\core`; `P` = `..\..\.venv\Scripts\python.exe -X utf8`.

## 0. Before anything
- The heart is a 2 x 2 red/pink heart; under water or in jellyfish light it looks BLUE (CLAUDE.md). Name it from the picture enlarged,
  not from "something red": torch flames, copper ore and my pointer were what I found at 23:10 in the quiz.
- `P preflight.py use item=pick` says whether a lock refuses (the dark guard refuses the pick's click with no light on me).

## 1. Get beside it, lit
- If `explore` ended with `something stands out at (+N, +M) tiles`: that is the place (from my middle, M up +: turn it into dy = -M).
- Walk to within reach on lit floor only: `P live.py send set_task go way=east tiles=K` with K = |dx| - 3 (the pick reaches about 4
  across and 4 down: CLAUDE.md "about 4 tiles down and 5 sideways"; this world's character: not measured). **NEVER RUN LIVE** for a heart.
- Up or down more than 3: not by walking. A stair (`tunnel aim=up_east`) or a descend beside it; never a drop whose floor is not lit.
- Light: if the last look shows me dark (`look` line, or the dark guard's refusal), `P live.py send set_task place item=torch at=beside`
  (refused under water by itself). **NEVER RUN LIVE** in this order.
- Look once, standing: `P live.py look`, and enlarge the heart's place; recompute (dx, dy) from THIS picture.

## 2. Mine it with the pick
- `P live.py do use item=pick dx=DX dy=DY seconds=2.5 --front --park`
  - seconds: the repo says "break it with the pickaxe (hold 2 s)" (`terraria/pilot.md`, source not stated, never measured by me);
    2.5 is that plus a margin. UNKNOWN for the copper pick of this character.
  - The `use` unit points at the tile itself (no smart cursor asked). Whether the smart cursor, if it is on, moves the pick to another
    tile near the crystal is OPEN (docs/revision_2026-12-20.md: "whether smart cursor disturbs smashing a crystal is open").
  - Its own check: the picture at that point changed (weak: the pick's swing counts too). **NEVER RUN LIVE** on a crystal.
- Then `P live.py look --park`: the heart must be GONE from its place in the picture (both of its tiles), and the pick-up text
  "Life Crystal" shows over me for about a second. If the heart is still there: once more with seconds=4, then look again. **NEVER RUN LIVE**.

## 3. See it in my hands
- `P live.py tell names ...` after reading the bar (or let the loop's names reader run): "Life Crystal" in a bar slot. If the bar was
  full it went into the bag: the names reading cannot see the bag; open the bag only in a lit, quiet place. **NEVER RUN LIVE**.
- A crystal left on the ground (bag full) shows as a small heart item lying there: walk over it (go 1-2 tiles). **NEVER RUN LIVE**.

## 4. Use it
- `P live.py do use item="life crystal" dx=1 dy=0 seconds=.3 --front --park` (select by name, one click; the item is consumed).
- Expect: the life reading rises by 20 (a crystal adds 20 to the maximum and fills it; 100 -> 120 on a fresh character) and one more
  heart shows in the row (readers: `life` in points; the hearts' cell count). **NEVER RUN LIVE**. The life reader at 11+ hearts (a second
  row) is not checked (docs/night_2026-12-21.md): from the 11th heart on, read the hearts from the picture myself.

## 5. After
- Note the place (depth, how far from spawn) and what was near: a heart often sits in a cave with more; `explore` on from here.
- The sixth heart in the player's hour came 13 film minutes into a new character (player_10, 787 s): that is the pace to beat.
