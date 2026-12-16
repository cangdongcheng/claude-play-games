"""How I see the ground: show.py OUT.png PICTURE ...      green solid, orange platform, blue water; untouched = empty; dark stays dark"""
import os, sys; sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np, ground as G
from PIL import Image, ImageDraw
out, names = sys.argv[1], sys.argv[2:]; sheet = Image.new("RGB", (1280, 720 * len(names)))
for i, n in enumerate(names):
    im = Image.open(n).convert("RGB"); e = G.Ground(); g, _ = e.read(im); s = im.size[0] / G.ACROSS; a = Image.fromarray(np.clip(np.asarray(im).astype(int) * 1.5, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(a, "RGBA")
    for y, x in zip(*np.nonzero((g > 0) & (g < 4))):
        c = {1: (40, 255, 90), 2: (255, 150, 0), 3: (60, 160, 255)}[int(g[y, x])]; q = ((x + e.at[0]) * s, (y + e.at[1]) * s); d.rectangle((*q, q[0] + s - 2, q[1] + s - 2), fill=c + (70,), outline=c + (255,))
    sheet.paste(a.resize((1280, 720)), (0, 720 * i))
sheet.save(out)
