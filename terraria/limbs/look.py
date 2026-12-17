"""Draws what I believe (atlas) beside what is true.   from look import show"""
from atlas import MID
def show(b, w, wide=12, high=10):
    x, y = int(w.x // 16), int(w.y // 16); sign = {0: ".", 1: "#", 2: "=", 3: "~", 4: "?", 5: "|", 6: "H"}
    for r in range(y - high, y + high + 1):
        me = lambda c: abs(c + .5 - w.x / 16) < 1 and y - 3 <= r < y
        print("".join("@" if me(c) else "|" if b.atlas.roped(c, r) else sign[b.atlas.at(c, r)] for c in range(x - wide, x + wide + 1)), "  ", "".join("@" if me(c) else sign[int(w.k[c, r])] if 0 <= c < w.w and 0 <= r < w.h else " " for c in range(x - wide, x + wide + 1)), r)
