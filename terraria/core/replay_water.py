"""core/replay_water.py   The water senses on real pictures, offline (sends nothing to the game).

    replay_water.py FILM T0 T1 way        each frame every .3 s is one read (as in the loop): view.water_ahead with sight on the
                                          frame and the minimap read at the film's own size; where the walk would have stopped
    replay_water.py build                 (re)build water_cases.json from its moments: the view's inputs read again from each
                                          moment's picture (films on E:, looks in runs/); truth and split are kept as labelled
    replay_water.py edge                  B: the minimap's water edge against the edge by eye, per split
    replay_water.py wet                   C: water.in_water against "I stand in water" by eye, per split
    replay_water.py cases                 D: view.cases (stop before water) on the store

The store (water_cases.json, "moments"): one picture each, labelled by eye 22 Dec on a tile ruler (sheets of the main view with
the minimap beside it): E / W = tiles from my centre to the near end of the water's surface that way, rounded up (1 = it starts
inside my own column; null = none within 20), wide (null = unknown), in_water = feet / waist / head / null, split by film
(tuned: the looks of 22 Dec 11:56-12:14, films claude_65 and claude_61; held out: claude_63 (death 86), 59, 60, 62, 55, 56,
player_10). A case is data: add a labelled moment, run build, run the three checks."""
import os, sys, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
import view, minimap, water
STORE = os.path.join(HERE, "water_cases.json"); RUNS = os.path.join(HERE, "runs"); FILMS = "E:/Claude Play Games/videos/"


def picture(src):
    """'look YYYYMMDD_HHMMSS' or 'FILM@t' -> RGB array at its own size (a film: the first frame at or after t)."""
    if src.startswith("look "): return np.asarray(Image.open(os.path.join(RUNS, src[5:] + "_look.png")).convert("RGB"))
    import av
    f, t = src.split("@"); t = float(t); c = av.open(FILMS + f + ".mkv"); s = c.streams.video[0]
    c.seek(int(max(0, t - 6) / s.time_base), stream=s, backward=True)
    for fr in c.decode(s):
        if float(fr.pts * s.time_base) >= t - .03: return fr.to_ndarray(format="rgb24")


def look_at(a):
    """The view's inputs as the loop reads them: sight and scene on the picture at 1920 x 1080, the minimap at its own size."""
    a19 = a if a.shape[1] == 1920 else np.asarray(Image.fromarray(a).resize((1920, 1080)))
    v = view.from_picture(a19, 0.0, 0.0); minimap._cache.clear()
    m = minimap.read(a); v["mm"] = {"W": list(m["W"]), "E": list(m["E"])} if m else None
    return {k: v[k] for k in ("wet", "floor", "mm")}


def load(path=STORE): return json.load(open(path, encoding="utf-8"))


def build(path=STORE, say=print):
    S = load(path); out = []
    for c in S["moments"]:
        a = picture(c["src"]); c["v"] = look_at(a); c["size"] = [a.shape[1], a.shape[0]]
        minimap._cache.clear(); c["wet_read"] = list(water.in_water(a)); out.append(c); say(c["src"], c["v"]["mm"] is not None)
    S["moments"] = out; json.dump(S, open(path, "w", encoding="utf-8"), indent=0); return S


def _edge(codes, n=25):
    return next((i + 2 for i, c in enumerate((codes or [])[:n]) if c == "water"), None)    # code i covers [i+1, i+2) tiles: "rounded up" is i + 2


def edge(path=STORE, say=print):
    """B: per split, moments with water within 20 by eye that way: the map's edge within 1 tile, more than 2 too far."""
    S = load(path); r = {}
    for c in S["moments"]:
        for way in ("E", "W"):
            t = c["truth"].get(way)
            if t is None or c["truth"].get("in_water"): continue
            got = _edge((c["v"]["mm"] or {}).get(way)); q = r.setdefault(c["split"], dict(n=0, near=0, far=0, rows=[]))
            q["n"] += 1; err = None if got is None else got - t
            q["near"] += err is not None and abs(err) <= 1; q["far"] += err is None or err > 2
            q["rows"].append((c["src"], way, t, got, err))
    for k, q in r.items():
        say(f"{k}: edges {q['n']}: within 1 tile {q['near']}, more than 2 too far (or unseen) {q['far']}")
        for row in q["rows"]: say("   ", *row)
    return r


def wet(path=STORE, say=print):
    """C: per split, water.in_water (as stored by build) against waist-or-deeper by eye; feet-only moments are not scored."""
    S = load(path); r = {}
    for c in S["moments"]:
        want = c["truth"].get("in_water"); got = (c.get("wet_read") or [None])[0]
        if want == "feet": continue
        q = r.setdefault(c["split"], dict(pos=0, hit=0, neg=0, false=0, bad=[]))
        if want in ("waist", "head"):
            q["pos"] += 1; q["hit"] += got is True
            if got is not True: q["bad"].append(("missed", c["src"], want, c.get("wet_read")))
        else:
            q["neg"] += 1; q["false"] += got is True
            if got is True: q["bad"].append(("false", c["src"], c.get("note"), c.get("wet_read")))
    for k, q in r.items():
        say(f"{k}: in water (waist or deeper) found {q['hit']} of {q['pos']}; dry moments read wet {q['false']} of {q['neg']}")
        for b in q["bad"]: say("   ", *b)
    return r


def as_cases(path=STORE):
    """The store in view.cases' shape (one case per moment and way)."""
    S = load(path); C = []
    for c in S["moments"]:
        for way, w in (("E", "east"), ("W", "west")):
            tr = {"edge": c["truth"].get(way), "wide": c["truth"].get("wide") or 99, "in_water": c["truth"].get("in_water") in ("waist", "head")}
            C.append(dict(id=f"{c['src']}:{w}", way=w, split=c["split"], truth=tr, v=c["v"]))
    return C


def replay(film, t0, t1, way, verbose=False):
    import av
    c = av.open(film); st = c.streams.video[0]; nxt = t0; run = 0; stops = []; n = 0; kinds = {}
    for fr in c.decode(st):
        t = float(fr.pts * st.time_base)
        if t < nxt: continue
        if t > t1: break
        nxt = t + .3; n += 1
        v = look_at(fr.to_ndarray(format="rgb24")); w = view.water_ahead(v, way)
        if w and w[0] in ("agree", "map alone", "sight alone") or (w and verbose): print(f"{t:6.1f} {w[0]:11s} {w[1]:5.1f} tiles, {w[2]} wide: {w[3]}")
        if w: kinds[w[0]] = kinds.get(w[0], 0) + 1
        run = run + 1 if w and w[0] in ("sight alone", "map alone") else 0
        if w and (w[0] == "agree" or (w[0] in ("sight alone", "map alone") and run >= 2)): stops.append((round(t, 1), w[0], round(w[1])))
    print(f"reads {n}; verdicts {kinds}; the walk would stop at: {stops[:8]}{' ...' if len(stops) > 8 else ''} ({len(stops)} reads)")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "edge"
    if what == "build": build()
    elif what == "edge": edge()
    elif what == "wet": wet()
    elif what == "cases": sys.exit(1 if view.cases(cases=as_cases()) else 0)
    else: replay(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], "-v" in sys.argv)
