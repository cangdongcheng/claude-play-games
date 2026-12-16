"""Get through a narrow hole or platform in the floor:  drop.py A|D [seconds down]

Tiny steps to that side, and after each one S. When the ground under the feet changes, we fall: then hold S on the way down.
"""
import subprocess, sys, time
import numpy as np
import autoplay as a, terra_io as t

side = sys.argv[1].upper(); down = sys.argv[2] if len(sys.argv) > 2 else "3"
little = lambda *w: subprocess.run([sys.executable, "little.py", "brave", *w], capture_output=True)
ground = lambda: t.grab(a.h, (628, 440, 828, 560)).astype(int)
for step in range(14):
    little(f"{side}0.2", ".1"); before = ground(); little("S0.3"); change = np.abs(ground() - before).sum(2) > 60
    if change.mean() > .25:
        little(f"S{down}"); print(f"through after {step + 1} steps"); break
else:
    print("no hole found")
