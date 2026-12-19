"""Print what radar.lines() sees on every film picture between two times: lines_test.py FOLDER FROM TO"""
import glob, sys
import numpy as np
from PIL import Image
import radar
for p in sorted(glob.glob(sys.argv[1] + "/*.jpg")):
    ms = int(p[-10:-4])
    if float(sys.argv[2]) <= ms / 1000 <= float(sys.argv[3]):
        im = Image.open(p); k = im.width / 1456
        got = radar.lines(np.array(im.crop([round(v * k) for v in radar.STRIP])))
        if got or "all" in sys.argv:
            print(ms / 1000, [round(v) for v in got], end=" | ")
print()
