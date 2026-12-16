"""The school book:  school.py [MINUTES]     examples for a small neural network that may one day steer me

Four times a second: a small picture of the game (182x102) with the keys and the mouse of that moment. Only while the
game is in front, and only the keys of the game. One file of ~1000 examples every four minutes in ../school/ (not in git).
"""
import os, sys, time
import numpy as np, win32api
from PIL import Image
import autoplay as a, terra_io as t

KEYS = {"A": 0x41, "D": 0x44, "S": 0x53, "W": 0x57, "jump": 0x20, "hook": 0x45, "potion": 0x48, "left": 1, "right": 2}
end = time.time() + 60 * float(sys.argv[1] if len(sys.argv) > 1 else 240)
home = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "school"); os.makedirs(home, exist_ok=True)
pictures, keys, mouse, when = [], [], [], []


def save():
    if len(when) > 20:
        np.savez_compressed(os.path.join(home, time.strftime("%m%d_%H%M%S.npz")), pictures=np.array(pictures, np.uint8), keys=np.array(keys),
                            mouse=np.array(mouse), when=np.array(when), names=np.array(list(KEYS)))
        print(time.strftime("%H:%M:%S"), len(when), "examples,", int(np.array(keys).any(1).sum()), "with a key", flush=True)
    for w in (pictures, keys, mouse, when):
        w.clear()


while time.time() < end:
    start = time.time()
    if t.is_foreground(a.h):
        held = [bool(win32api.GetAsyncKeyState(v) & 0x8000) for v in KEYS.values()]
        g = t.grab(a.h, (0, 0, 1456, 819)); pictures.append(np.asarray(Image.fromarray(g).resize((182, 102), Image.BILINEAR)))
        keys.append(held); mouse.append(win32api.GetCursorPos()); when.append(start)
        if len(when) >= 1000:
            save()
    time.sleep(max(.01, .25 - (time.time() - start)))
save()
