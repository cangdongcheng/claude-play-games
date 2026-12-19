"""The bag and the crafting window, big enough to read: craftview.py   -> bag_now.png on the game drive; picture / 1.6 = screen"""
import os, gamepad, films, terra_io as t
from PIL import Image
g = t.grab(gamepad.hwnd(), (0, 0, 400, 819)); p = os.path.join(films.folder("ground"), "bag_now.png"); Image.fromarray(g.copy()).resize((640, 1310)).save(p); print(p)
