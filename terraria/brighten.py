"""now.png = strips of the game at X0 Y0 X1 Y1, brightened and enlarged, for spotting things in the dark."""
import sys
import numpy as np
from PIL import Image
import terra_io as t
box = tuple(map(float, sys.argv[1:5]))
a = np.clip(t.grab(t.find_terraria(), box).astype(float) * float(sys.argv[5] if len(sys.argv) > 5 else 3), 0, 255).astype("uint8")
h, w = a.shape[:2]
half = w // 2
s = Image.new("RGB", (half * 2, h * 4 + 10))
for i in range(2):
    s.paste(Image.fromarray(a[:, i * half:(i + 1) * half]).resize((half * 2, h * 2), 0), (0, i * (h * 2 + 10)))
s.save("now.png")
