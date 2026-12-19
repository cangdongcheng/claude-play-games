"""Open the world map (M), zoom in, then: map_hearts.py      lists spots with the map colour of a Life Crystal (hue of 174,24,69)
A spot is shown in the 1456x819 coordinates of my hands; hover there and the game writes its name."""
import numpy as np
from PIL import Image
import gamepad, terra_io as t

im = t.grab(gamepad.hwnd(), (0, 0, 1456, 819)).astype(float)
k = im.shape[1] / 1456
r, g, b = im[..., 0], im[..., 1], im[..., 2]
want = np.array([174, 24, 69]) / 174
near = (r > 14) & (abs(g / np.maximum(r, 1) - want[1]) < .13) & (abs(b / np.maximum(r, 1) - want[2]) < .13)
n = int(8 * k); h, w = near.shape[0] // n, near.shape[1] // n
m = near[:h * n, :w * n].reshape(h, n, w, n).sum((1, 3))
for y, x in zip(*np.where(m >= 4)):
    box = np.s_[y * n:y * n + n, x * n:x * n + n]
    print(f"{(x + .5) * 8:.0f},{(y + .5) * 8:.0f}  {m[y, x]} px  colour {im[box][near[box]].mean(0).round()}")
Image.fromarray(im.astype("uint8")).resize((1456, 819)).save("hearts_map.png")
