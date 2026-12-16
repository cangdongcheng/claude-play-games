"""Right-click a chest at X Y, save what it holds as NAME.png, and close it again if it opened: peek.py X Y NAME"""
import subprocess, sys
import numpy as np
from PIL import Image
import terra_io as t
h = t.find_terraria()
subprocess.run([sys.executable, "talk_to.py", sys.argv[1], sys.argv[2]])
import time; time.sleep(.4)
im = Image.fromarray(t.grab(h, (0, 0, 560, 400)))
im.save(sys.argv[3] + ".png")
red = np.array(im).astype(int)
print(sys.argv[3], "open" if ((red[:, :, 0] > 80) & (red[:, :, 0] < 130) & (red[:, :, 1] < 60)).mean() > .04 else "closed")
