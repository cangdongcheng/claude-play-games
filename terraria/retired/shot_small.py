"""now.png: the whole game picture, 1092 wide (x 1.333 = reference coordinates)."""
import os
from PIL import Image
import terra_io as t


def save():
    here = os.path.dirname(os.path.abspath(__file__))
    Image.fromarray(t.grab(t.find_terraria(), (0, 0, 1456, 819))).resize((1092, 614)).save(os.path.join(here, "now.png"))
