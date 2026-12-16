"""Does air() count the bubbles in my own dashcam film? The expected numbers were read off the pictures."""
import numpy as np
from PIL import Image
from little_hands import air

WANT = {"150555_lost_112": (7, 9), "150612_lost_98": (0, 8), "152705_lost_64": (0, 1), "152719_lost_137": (0, 0), "151111": None}
for name, want in WANT.items():
    if not want:
        continue
    g = np.asarray(Image.open(f"near_misses/{name}.jpg").convert("RGB")).astype(float).sum(2)
    got = [air(g[j * 243 + 60:j * 243 + 88, i * 403 + 112:i * 403 + 296]) or 0 for j in range(3) for i in range(4)]
    print("ok  " if min(got) >= want[0] and max(got) <= want[1] and max(got) > 0 or max(want) == max(got) == 0 else "BAD ", name, got)

from little_hands import Lungs
def swim(*seen):
    """One look each 0.1 s; returns the smallest number of bubbles believed."""
    lungs = Lungs(); return min(lungs.left(s, 1000 + i / 10) for i, s in enumerate(seen))
text = swim(*[9] * 10, *[3] * 20, *[8] * 10)
late = swim(*[9] * 20, *[2] * 200)
gone = swim(*[int(10 - i / 23) for i in range(200)], *[None] * 30)
dry = swim(*[None] * 50, *[9] * 5, *[None] * 50)
print("ok  " if text > 6 and late <= 3 and gone == 0 and dry >= 9 else "BAD ", "lungs", text, late, gone, dry)
