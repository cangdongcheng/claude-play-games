"""The land around me, five times bigger: zoom.py [COLS]   -> zoom.png on the game drive; me in the middle, 45.5 points = 1 tile; also 'ref' ticks"""
import os, gamepad, films, terra_io as t
from PIL import Image
g = t.grab(gamepad.hwnd(), (608, 285, 848, 525)); p = os.path.join(films.folder("ground"), "zoom.png"); Image.fromarray(g.copy()).resize((960, 960), 0).save(p); print(p, "ref = picture/4 + (608, 285); 48.6 points = 1 tile")
