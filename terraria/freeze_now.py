"""Freeze the game at once and confirm that it stopped moving."""
import time
import numpy as np
import terra_io as t, windows

h = t.find_terraria()
print("parked", windows.park())
time.sleep(.4)
a = t.grab(h, (500, 250, 960, 700)).astype(int)
time.sleep(1.5)
d = np.abs(t.grab(h, (500, 250, 960, 700)).astype(int) - a).mean()
print("FROZEN" if d < .05 else "STILL MOVING", f"(change {d:.3f})")
