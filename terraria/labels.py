"""Hover over places in an open chest or bag and paste all the name tags into labels.png: labels.py X Y [X Y ...]"""
import sys, time
from PIL import Image
import terra_io as t, probe_hunter as p, windows
h = t.find_terraria()
if not t.is_foreground(h):
    windows.bring_to_front(h); time.sleep(.4)
c = p.Controls(h, False)
v = list(map(float, sys.argv[1:])); spots = list(zip(v[::2], v[1::2]))
out = Image.new("RGB", (1500, 190 * ((len(spots) + 3) // 4)))
for i, (x, y) in enumerate(spots):
    c.aim(x, y); time.sleep(.25)
    im = Image.fromarray(t.grab(h, (x - 10, y - 5, x + 270, y + 135)))
    out.paste(im.resize((370, 185)), (i % 4 * 375, i // 4 * 190))
out.save("labels.png")
