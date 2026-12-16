"""The last nine things player.py believed to see, on one sheet: roll.png"""
import glob, os
from PIL import Image
f = sorted(glob.glob("eyes/*.jpg"), key=os.path.getmtime)[-9:]; o = Image.new("RGB", (1500, 363 * ((len(f) + 2) // 3) + 100))
for i, n in enumerate(f):
    o.paste(Image.open(n).resize((500, 363)).point(lambda v: min(255, int((v / 255) ** .7 * 255))), ((i % 3) * 500, (i // 3) * 363))
o.paste(Image.open("now.png").crop((0, 0, 260, 50)).resize((520, 100)), (0, o.height - 100)); o.save("roll.png")
