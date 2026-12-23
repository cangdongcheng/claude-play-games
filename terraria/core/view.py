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
    out["floor"] = dict(s["floor"]) if s else None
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
    # 22 Dec (death 86: I ran into a surface lake). Two independent witnesses for water, no width tuned to a film: sight's bodies
    # of water in the main view (any width), and the game's own minimap (core/minimap.py: drawn from tile data, 1 px a tile, blind
    # for about 16 tiles round my head icon and for anything not yet seen). water_ahead() below weighs them.
    out["wet"] = [(w["dx"], w["dy"], w["c1"] - w["c0"]) for w in (s or {}).get("water", [])]
    try:
        import minimap; m = minimap.read(a)
        out["mm"] = {"W": list(m["W"]), "E": list(m["E"])} if m else None
    except Exception as e: out["mm"] = None; out["why"] = (out["why"] + "; " if out["why"] else "") + f"minimap: {type(e).__name__}: {str(e)[:60]}"
    try: import groundline; out["far"] = groundline.read(a)      # the ground's line to the screen's edge (23 Dec: a run outran 9 columns)
    except Exception as e: out["far"] = None; out["why"] = (out["why"] + "; " if out["why"] else "") + f"groundline: {type(e).__name__}: {str(e)[:60]}"
    try: import opensky; out["sky"] = opensky.read(a)             # am I under the open sky (23 Dec: a surface walk went 13 tiles into a hill)
    except Exception as e: out["sky"] = None; out["why"] = (out["why"] + "; " if out["why"] else "") + f"opensky: {type(e).__name__}"
    _night_ground(out, a, sc)
    out["things"] = [dict(dx=e["dx"], dy=e["dy"], what=f"stands out {e.get('w', 1)}x{e.get('h', 1)} tiles") for e in (sc or {}).get("things", [])]
    return out


NIGHT = 40.0                     # live.NIGHT: the upper band's mean brightness under which it is night


def _night_ground(out, a, sc):
    """23 Dec (runs/20261223_100605_look.png: a black slope falling away read as nine columns of level ground, floor 59): sight takes a tile
    with any light at all (2 of 255) for seen ground, because underground an unseen tile is exactly black. Under the open sky by night
    that premise is false: the sky and the backdrop are drawn behind black ground. There a column is ground only where scene's reading
    knows its height; where it does not, it is not seen: "dark" (unknown is not floor). Day and caves: unchanged."""
    if (out.get("sky") or {}).get("state") != "open" or sc is None: return
    H, W = a.shape[:2]; k = W / 1456.0
    if a[int(68 * k):int(228 * k), int(341 * k):int(1138 * k)].mean() >= NIGHT: return
    g = sc.get("ground") or {}; n = 0
    for way, sgn in (("W", -1), ("E", 1)):
        for i, c in enumerate(out[way]):
            if isinstance(c, int) and g.get(sgn * (i + FIRST)) is None: out[way][i] = "dark"; n += 1
        if out.get("floor"):
            m = next((i for i, c in enumerate(out[way]) if c == "dark"), None)
            if m is not None: out["floor"][way] = min(out["floor"][way], m + FIRST - 1)
    out["night_dark"] = n


REACH = 16                       # tiles: sight's water this near ahead is judged (I run 12 tiles/s, coast 3, read every .3 s: 2 reads = 7 tiles)
MY_WIDTH = 3                     # tiles: water narrower than my own body's footprint plus a step is stepped over, not an obstacle


def water_ahead(v, way, moved=0.0, reach=REACH):
    """Is there water ahead `way` that a walk should stop before? -> (verdict, tiles to it, tiles wide, why) or None.
        "agree"        sight sees it and the minimap shows water in the same place: two witnesses, stop
        "sight alone"  sight sees it and there is no minimap at all: one witness, the caller wants it in two reads running
        "unchecked"    sight sees it where the minimap is blind (the 16 tiles under my icon, or not seen yet): NOT a stop. Replayed on
                       film claude_63 (22 Dec, 172 s of forest): sight alone reported 21 small "waters" (3-8 tiles wide) that were
                       not there; anything wider reaches past the blind zone and is compared. What is left unchecked is small, and
                       the walk's own reflex (wet -> back out by the bank I came from) is the answer to it, not a guess here.
        "map alone"    the minimap shows water within reach and sight has no lit floor reaching that far: one witness, same
        "vetoed"       sight sees it, the minimap shows GROUND there: the game's own tile data wins, no stop (the caller may count them)
    Nearest judged body first. Where the two cannot be compared nothing is concluded from the comparison."""
    if not v: return None
    sd = 1 if way == "east" else -1; codes = (v.get("mm") or {}).get("E" if sd > 0 else "W")
    out = []
    for dx, dy, wide in v.get("wet") or ():
        d = dx * sd - moved
        if not (2 < d <= reach and -3 <= dy <= 25) or wide < MY_WIDTH: continue
        seen = [codes[k - 1] for k in range(int(d) + 1, int(d + wide) + 1) if codes and 1 <= k <= len(codes) and codes[k - 1] not in ("icon", "dark")]
        wet = sum(c == "water" for c in seen); dry = sum(isinstance(c, int) for c in seen)
        if seen and wet >= dry and wet: out.append(("agree", d, wide, f"sight and the minimap ({wet} of {len(seen)} columns water)"))
        elif seen and dry > wet: out.append(("vetoed", d, wide, f"sight says water, the minimap shows ground in {dry} of {len(seen)} columns there"))
        elif codes is None: out.append(("sight alone", d, wide, "no minimap to compare with"))
        else: out.append(("unchecked", d, wide, "sight says water where the minimap is blind (under my icon, or not seen yet)"))
    # 22 Dec (film claude_65, a sunlit desert lake, 4 walks): sight saw no water on any of 9 live looks there (its colours are torch-lit
    # and unlit water; teal by day is neither) and its lit "floor" ran straight across the lake's surface (59 tiles), so the old
    # rule "map alone only where sight has no lit floor that far" let the blind witness overrule the one that saw it (the minimap
    # showed the lake 5 tiles ahead before walk 1, 17 ahead in walk 4). A lit floor is not evidence against water: sight cannot
    # tell a lit surface of water from ground it can walk. So the map's water is always weighed, and where sight also sees water
    # (agree) the nearer edge of the two is the one stood before (the map is tile data; sight's edge was 10 tiles too far, walk 3).
    if codes:
        k = next((i + 1 for i, c in enumerate(codes) if c == "water"), None)
        if k is not None and 2 < k - moved <= reach + 4 and _run(codes, k - 1) >= MY_WIDTH:      # the width rule sight's bodies have (a one-column
            m = ("map alone", k - moved, _run(codes, k - 1), "the minimap shows water (sight does not)")    # "water" on film claude_63 at 141.7 s was none)
            ag = [o for o in out if o[0] == "agree"]
            if ag and m[1] < min(o[1] for o in ag):
                a = min(ag, key=lambda o: o[1]); out.append(("agree", m[1], a[2], a[3] + f"; the edge from the minimap, {a[1] - m[1]:.0f} tiles nearer than sight's"))
            elif not ag: out.append(m)
    live = sorted((o for o in out if o[0] not in ("vetoed", "unchecked")), key=lambda o: (o[1], o[0] != "agree"))
    return live[0] if live else (out[0] if out else None)


def _run(codes, i):
    """Columns of water in a row from codes[i] (the map's width of the body ahead; icons inside it are not counted as an end)."""
    n = 0
    while i < len(codes) and codes[i] in ("water", "icon"): n += codes[i] == "water"; i += 1
    return n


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


CASES = os.path.join(HERE, "water_cases.json")
STOPS = ("agree", "sight alone", "map alone")
NEAR_OK = 4                      # tiles: a stop's distance may be this far off the edge by eye (labels +-1, a tile column is +-1)


def cases(say=print, path=CASES, cases=None):
    """water_ahead on the labelled moments of water_cases.json (cut from films and live looks; see its doc). Per split: water due
    (an edge within REACH, at least MY_WIDTH wide, past my body) found / missed, and stop verdicts where none is due (false).
    One read each: the walk's own rule (two reads running for one witness without memory) is not judged here. -> the false count."""
    import json
    if cases is None:
        S = json.load(open(path, encoding="utf-8"))
        if "cases" in S: cases = S["cases"]
        else: import replay_water; cases = replay_water.as_cases(path)   # the store holds labelled moments since 22 Dec evening
    C = cases; out = {}
    for c in C:
        tr = c["truth"]
        if tr.get("in_water"): continue
        w = water_ahead(c["v"], c["way"]); stop = bool(w and w[0] in STOPS); e = tr.get("edge")
        due = e is not None and 2 < e <= REACH and tr.get("wide", 99) >= MY_WIDTH
        r = out.setdefault(c["split"], dict(due=0, found=0, near=0, missed=[], false=[], right=0))
        if due:
            r["due"] += 1
            if stop: r["found"] += 1; r["near"] += abs(w[1] - e) <= NEAR_OK; r.setdefault("left", []).append((c["id"], e, round(w[1], 1), w[0]))
            else: r["missed"].append((c["id"], e, w and w[0]))
        elif stop and not (e is not None and e <= 2): r["false"].append((c["id"], e, w[0], round(w[1], 1)))
        else: r["right"] += 1
    bad = 0
    for k, r in out.items():
        say(f"{k}: water due {r['due']}: found {r['found']} ({r['near']} within {NEAR_OK} tiles of the edge by eye), missed {len(r['missed'])}; "
            f"none due {r['right'] + len(r['false'])}: false stops {len(r['false'])}")
        for m in r.get("left", []): say("   stop  ", m[0], f"edge by eye {m[1]} tiles, reported {m[2]} ({m[3]})")
        for m in r["missed"]: say("   missed", *m)
        for f in r["false"]: say("   false ", *f)
        bad += len(r["false"])
    return bad


if __name__ == "__main__":
    if sys.argv[1:2] == ["test"]: test()
    if sys.argv[1:2] == ["cases"]: sys.exit(1 if cases() else 0)
