"""Save the game picture as now.png, plus the invasion bar enlarged below it."""
import os
from PIL import Image
import terra_io as t

h = t.find_terraria()
a = Image.fromarray(t.grab(h, (0, 0, 1456, 819)))
out = Image.new("RGB", (1092, 734))
out.paste(a.resize((1092, 614)))
out.paste(a.crop((1280, 735, 1456, 819)).resize((251, 120)), (0, 614))
out.paste(a.crop((1230, 260, 1456, 365)).resize((258, 120)), (270, 614))
out.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "now.png"))
