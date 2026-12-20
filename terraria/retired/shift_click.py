"""Shift + click in an open shop or chest:  shift_click.py X,Y[*TIMES] ...    moves, sells or buys without carrying it on the pointer. Saves the bag's picture."""
import sys, time, os
import win32api
import gamepad, films, probe_hunter as p, terra_io as t
from PIL import Image

h = p.Controls(gamepad.hwnd(), False); gamepad.front()
shift = lambda up: win32api.keybd_event(0x10, win32api.MapVirtualKey(0x10, 0), up, 0)
try:
    for w in sys.argv[1:]:
        xy, _, n = w.partition("*"); h.aim(*map(int, xy.split(","))); time.sleep(.25)
        for _ in range(int(n or 1)):
            shift(0); time.sleep(.1); h.press(); time.sleep(.09); h.release(); time.sleep(.1); shift(2); time.sleep(.2)
finally:
    shift(2)
h.aim(728, 330); time.sleep(.3)
path = os.path.join(films.folder("ground"), "bag_now.png"); g = t.grab(gamepad.hwnd(), (0, 0, 760, 420)); Image.fromarray(g.copy()).resize((1520, 840)).save(path); print(path)
