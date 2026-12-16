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
