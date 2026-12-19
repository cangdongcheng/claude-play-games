"""Night vision:  dark.py      the whole game picture with its darkest values stretched, saved as dark.png, and dark red spots listed"""
import numpy as np
from PIL import Image
import gamepad, terra_io as t

gamepad.front(); g = t.grab(gamepad.hwnd(), (0, 0, 1456, 819)).astype(float)
k = g.shape[1] / 1456
Image.fromarray((255 * (g / 255) ** .38).clip(0, 255).astype(np.uint8)).resize((1456, 819), Image.BOX).save("dark.png")
r, gr, b = (g[:, :, i] for i in range(3)); red = (r > 6) & (r > 2.6 * gr) & (r > 2.2 * b)
n = int(12.14 * k); h, w = red.shape[0] // n, red.shape[1] // n
m = red[:h * n, :w * n].reshape(h, n, w, n).mean((1, 3))
for y, x in zip(*np.where(m > .45)):
    X, Y = (x + .5) * n / k, (y + .5) * n / k
    if Y > 90 and not (X > 1225 and Y < 260):
        print(f"dark red at {X:.0f},{Y:.0f}: {(X - 728) / 12.14:+.0f} sideways, {(Y - 409) / 12.14:+.0f} down, {m[y, x]:.2f}")
