"""Live test:  live.py SECONDS      takes a full size picture of the game every 1.5 s (only while it is in front), keeps it; live_exam.py reads them later, so that player.py has the computer for itself"""
import os, sys, time; sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np, autoplay as a, terra_io as t, films, ground as G
from PIL import Image
D = films.folder("ground") + "/live"; os.makedirs(D, exist_ok=True); e = G.Ground(); end = time.time() + float(sys.argv[1]); n = 0; spent = []
while time.time() < end:
    if t.is_foreground(a.h):
        im = t.grab(a.h, (0, 0, t.REF_W, t.REF_H)); n += 1; s = time.time()
        name = time.strftime("live_%H%M%S"); Image.fromarray(im).save(f"{D}/{name}.png", compress_level=1); spent.append(time.time() - s)
    time.sleep(max(.1, 1.5 - (spent[-1] if spent else 0)))
print(n, "pictures", im.shape, "seconds to save", np.median(spent).round(3), "worst", max(spent).__round__(3))
