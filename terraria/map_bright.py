"""The big map with the dark edges made visible:  map_bright.py [X0 Y0 X1 Y1]     M first; then read mid.png

Everything a torch ever touched is on the map, only too dark for the eye. Black cones that run out to the side are doors
nobody went through: plan the next trip from them, instead of guessing in the cave.
"""
import sys
import numpy as np
from PIL import Image
import gamepad, terra_io as t

box = tuple(map(int, sys.argv[1:5])) if len(sys.argv) > 4 else (0, 0, 1456, 819)
g = t.grab(gamepad.hwnd(), box)[:, :, :3].astype(float)
m = g.max(2, keepdims=True); out = np.clip(g * np.minimum(8, 230 / np.maximum(m, 1)), 0, 255).astype("uint8")
i = Image.fromarray(out); s = 1520 / i.width; i.resize((1520, int(i.height * s)), 0).save("mid.png")
