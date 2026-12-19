"""The dashcam:  dashcam.py     keeps the last 4 seconds in memory and saves them whenever I get hurt

An idea from self-driving cars: the rare bad moments teach the most, so those are the ones worth keeping. Each wound
becomes one sheet of 12 small pictures (3 a second, the last one after the hit) in near_misses/, named by time and loss.
"""
import os, time
from collections import deque
import numpy as np
from PIL import Image
import gamepad, terra_io as t
from little_hands import red

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "near_misses"); os.makedirs(HERE, exist_ok=True)
film = deque(maxlen=11); hearts = deque(maxlen=6); quiet = 0


def look():
    return Image.fromarray(np.asarray(t.grab(gamepad.hwnd(), (478, 259, 978, 559)))[:, :, :3].astype("uint8")).resize((400, 240))


while True:
    time.sleep(.33)
    if not t.is_foreground(gamepad.hwnd()):
        film.clear(); hearts.clear(); continue
    film.append(look()); hearts.append(red())
    lost = max(hearts) - hearts[-1]
    if lost > 60 and hearts[-1] > 0 and time.time() > quiet and len(film) > 5:
        time.sleep(.33); shots = list(film) + [look()]; quiet = time.time() + 4
        sheet = Image.new("RGB", (1610, 730))
        for n, s in enumerate(shots):
            sheet.paste(s, (403 * (n % 4), 243 * (n // 4)))
        name = f"{time.strftime('%H%M%S')}_lost_{lost}.jpg"; sheet.save(os.path.join(HERE, name)); print(name, flush=True)
        hearts.clear()
