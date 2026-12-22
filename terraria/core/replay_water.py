"""core/replay_water.py   What would the walk's water judgement have done on a real film?  replay_water.py FILM T0 T1 way
Each frame every .3 s is one read (as in the loop): view.water_ahead with sight on the frame and the minimap read at the film's own
size. Prints every verdict that is not None and where the walk would have stopped (agree, or one witness twice running)."""
import sys, numpy as np, av
from PIL import Image
import view, minimap
film, t0, t1, way = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
c = av.open(film); st = c.streams.video[0]; nxt = t0; run = 0; stops = []; n = 0; kinds = {}
for fr in c.decode(st):
    t = float(fr.pts * st.time_base)
    if t < nxt: continue
    if t > t1: break
    nxt = t + .3; n += 1
    a0 = fr.to_ndarray(format="rgb24"); a = np.asarray(Image.fromarray(a0).resize((1920, 1080)))
    v = view.from_picture(a, t, 0)
    try: m = minimap.read(a0); v["mm"] = {"W": list(m["W"]), "E": list(m["E"])} if m else None
    except Exception: v["mm"] = None
    w = view.water_ahead(v, way)
    if w and w[0] in ("agree", "map alone", "sight alone") or (w and "-v" in sys.argv): print(f"{t:6.1f} {w[0]:11s} {w[1]:5.1f} tiles, {w[2]} wide: {w[3]}")
    if w: kinds[w[0]] = kinds.get(w[0], 0) + 1
    run = run + 1 if w and w[0] in ("sight alone", "map alone") else 0
    if w and (w[0] == "agree" or (w[0] in ("sight alone", "map alone") and run >= 2)): stops.append((round(t, 1), w[0], round(w[1])))
print(f"reads {n}; verdicts {kinds}; the walk would stop at: {stops[:8]}{' ...' if len(stops) > 8 else ''} ({len(stops)} reads)")
