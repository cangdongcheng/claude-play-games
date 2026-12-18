"""count_slain.py FILM...   find every "You were slain" in my films: pink text in the middle of the game picture. Prints film time of each death."""
import sys, av, numpy as np
for f in sys.argv[1:]:
    c = av.open(f); v = c.streams.video[0]; v.thread_type = "AUTO"; last = -99; n = 0; deaths = []
    for fr in c.decode(v):
        n += 1
        if n % 10: continue
        t = float(fr.pts * v.time_base); g = fr.to_ndarray(format="rgb24"); H, W = g.shape[:2]; gw = int(W * .71)
        box = g[int(H * .42):int(H * .5), int(gw * .38):int(gw * .62)].astype(int)
        pink = ((box[..., 0] > 200) & (box[..., 1] > 90) & (box[..., 1] < 180) & (box[..., 2] > 90) & (box[..., 2] < 180)).mean()
        if pink > .02 and t - last > 20: deaths.append(round(t)); 
        if pink > .02: last = t
    print(f.split("/")[-1], "deaths at film seconds", deaths, flush=True)
