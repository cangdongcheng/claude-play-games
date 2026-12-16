"""Crop around the player from now.png, brightened for caves: look.py [half width] -> mid.png"""
import sys
from PIL import Image
w = int(sys.argv[1]) if len(sys.argv) > 1 else 275
im = Image.open("now.png").convert("RGB")
x, y, h = 546, 307, int(w * .7)
im = im.crop((x - w, max(0, y - h), x + w, min(614, y + h)))
im = im.resize((1250, int(1250 * im.height / im.width)))
im.point(lambda v: min(255, int((v / 255) ** .6 * 255))).save("mid.png")
