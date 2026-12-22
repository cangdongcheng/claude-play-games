"""core/view.py   What a lit look shows AHEAD, per column, for holds.Explore (21 Dec night). The same shape as world.World.view().

    v = view.from_picture(a, t, x)   -> dict(t, x, E=[code, ...], W=[code, ...], things=[dict(dx, dy, what)], src) or None
    view.py test                      the codes on the looks of 21 Dec 22:xx-23:xx (a print, no truth: sight.py and scene.py have their own)

A code per column, from the first column ahead of my body outward (VIEW_SPAN of them):
    int      the ground's height there from my feet's row (+ a rise, - a drop), seen (Explore judges each against the one before)
    "wall"   (world only) solid past what is read    "deep"  (world only) no floor in what is read    "drop"  (world only) a lit lip, floor not lit
    "water"  lit water at my feet's row or under it                                  "dark"  not seen: UNKNOWN, never floor
How (no new reader: the two that exist, each through try/except; sight.py may still change):
    sight.sight(a)   floor W / E = lit floor tiles from my body (ends at black or water), water bodies (way, dx, dy)
    scene.read(a)    ground {dx: h | None} per column round me (None = unknown), things that stand out (dx, dy, w, h)
    A column is seen floor when it lies within sight's lit floor; its height is scene's when scene knows it, else 0 (WEAK: sight
    sees the rows at my feet, not a floor: a lit pit lip with a dark bottom reads as level unless scene saw the drop). Water from
    sight's bodies (a surface within 3 rows of my feet). With sight failing: scene alone (None = dark). Both failing: None.
Weak: scene's ground held out 15 of 19 (20 Dec); its "things" include my own torch flames and text (holds.Explore filters the
torches it placed and what was already in view at its start). sight costs about 100 ms on a 1920 x 1080 picture (measured 21 Dec
night, 57 looks: 82-153 ms): read at most every EVERY s. NOT VALIDATED LIVE."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]

VIEW_SPAN = 9                    # scene.SPAN: columns read each way
JUMP, DROP_MAX = 5, 6            # scene.JUMP; scene.step_ahead's pit
EVERY = .3                       # s between two reads (sight's cost)
WIDE = 20                        # tiles: a body of water this wide is a lake to stop before (film claude_63: the lake read 31-33, false bodies 10-17)
FIRST = 2                        # sight: my body covers dx -1..1, the first column ahead is dx 2


def from_picture(a, t, x):
    if a is None: return None
    s = sc = None; why = []
    try:
        import sight; s = sight.sight(a)
    except Exception as e: why.append(f"sight: {type(e).__name__}: {str(e)[:60]}")
    try:
        import scene; sc = scene.read(a)
    except Exception as e: why.append(f"scene: {type(e).__name__}: {str(e)[:60]}")
    if s is None and sc is None: return None
    out = dict(t=t, x=x, src="+".join(n for n, v in (("sight", s), ("scene", sc)) if v is not None), why="; ".join(why))
    for way, sgn in (("W", -1), ("E", 1)):
        floor = s["floor"][way] if s else None
        wet = []                                                     # (dx from, dx to) of each body of water near my feet's row
        for w in (s or {}).get("water", []):
            if -3 <= w["dy"] <= 3:
                span = w["c1"] - w["c0"]
                wet.append((w["dx"], w["dx"] + span) if w["dx"] >= 0 else (w["dx"] - span, w["dx"]))
        codes = []
        for d in range(1, VIEW_SPAN + 1):
            dx = sgn * (d + FIRST - 1)
            h = (sc or {}).get("ground", {}).get(dx) if sc else None
            if s is not None:
                if any(lo <= dx <= hi for lo, hi in wet): codes.append("water"); continue
                if floor is None or abs(dx) > floor: codes.append("dark"); continue
                h = 0 if h is None else h
            elif h is None: codes.append("dark"); continue
            codes.append(int(h))                                       # heights from my feet: holds.Explore judges rise and drop column by column
        out[way] = codes
    # 22 Dec (death 86: I ran into a surface lake): the wide bodies of water sight sees, any distance, for holds.Go's stop before
    # water. On film claude_63 the lake (32 tiles wide) read at 23 and at 8 tiles ahead; the false ones there were 3-9 wide.
    out["wet"] = [(w["dx"], w["dy"], w["c1"] - w["c0"]) for w in (s or {}).get("water", []) if w["c1"] - w["c0"] >= WIDE]
    out["things"] = [dict(dx=e["dx"], dy=e["dy"], what=f"stands out {e.get('w', 1)}x{e.get('h', 1)} tiles") for e in (sc or {}).get("things", [])]
    return out


def ahead(v, way, moved=0.0):
    """The codes ahead `way` ('east'/'west') with the view shifted by `moved` tiles gone that way since it was read."""
    if not v: return None
    A = list(v["E" if way == "east" else "W"]); k = int(moved + .5) if moved > 0 else 0
    return A[k:] if moved >= -.5 else ["dark"] + A


def test():
    import glob, numpy as np
    from PIL import Image
    for p in sorted(glob.glob(os.path.join(HERE, "runs", "20261221_2[23]*look.png")))[-12:]:
        a = np.asarray(Image.open(p).convert("RGB")); v = from_picture(a, 0.0, 0.0)
        print(os.path.basename(p), v and v["src"], "E", v and v["E"], "W", v and v["W"], "things", v and len(v["things"]))


if __name__ == "__main__":
    if sys.argv[1:2] == ["test"]: test()
