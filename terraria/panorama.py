"""Panorama:  panorama.py [PICTURES] [SECONDS]    strips of the land around me while the fighter walks, one below the other

For finding flowers, chests and entrances with my own eyes: each strip is the full width of the screen, 120 tiles, at full sharpness,
cut in two halves. Saved as panorama.png on the game drive.
"""
import sys, time
import autoplay as a, films, os, terra_io as t
from PIL import Image

n, pause = int(sys.argv[1]) if len(sys.argv) > 1 else 4, float(sys.argv[2]) if len(sys.argv) > 2 else 8
out = []
for i in range(n):
    g = t.grab(a.h, (0, 250, 1456, 500)); im = Image.fromarray(g.copy()); out.append((time.strftime("%X"), im)); i < n - 1 and time.sleep(pause)
w, h = out[0][1].size; sheet = Image.new("RGB", (w, h * n))
for i, (_, im) in enumerate(out):
    sheet.paste(im, (0, i * h))
path = os.path.join(films.folder("ground"), "panorama.png"); sheet.save(path); print(path, sheet.size, *(q[0] for q in out))
