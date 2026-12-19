"""Fly along a line of points and keep a picture at each: scout.py WEST,HEIGHT WEST,HEIGHT ...  -> scout.png"""
import sys, time
from PIL import Image
import autoplay as a, collect, probe_hunter as p, terra_io as t, windows

stops = [tuple(map(int, s.split(","))) for s in sys.argv[1:]]
a.front(); a.key(p.SAFE_SLOT); a.saucer()
f = collect.Pilot(a.h, (2500, 4300), heights=(200, 620))
f.c.aim(728, 200)
pics = []
try:
    while f.look() and f.blind() > .7 and len(f.trace) < 30:
        time.sleep(.05)
    for x, up in stops:
        ok = f.go(x, up, 25)
        f.steer("")
        pics.append(Image.fromarray(t.grab(a.h, (0, 0, 1456, 819))).resize((728, 410)))
        print(x, up, "->", f.x, f.up, f.why, f.late[-1:], flush=True)
        if not ok:
            break
finally:
    f.steer(""); windows.park()
sheet = Image.new("RGB", (1456, 410 * ((len(pics) + 1) // 2)))
for i, im in enumerate(pics):
    sheet.paste(im, (i % 2 * 728, i // 2 * 410))
sheet.save("scout.png")
